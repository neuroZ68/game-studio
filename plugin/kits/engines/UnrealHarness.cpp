// FROM DOCUMENTATION, NEVER COMPILED OR RUN (no Unreal on the computer where it was written, December 2026, documentation of 5.9). Expect to repair names on the first build.
// The idea of UnityHarness.cs and godot_harness.gd for Unreal: one file in the game module (Source/MyGame/UnrealHarness.cpp), asleep unless the command line has -HarnessDo.
//
//   UnrealEditor.exe C:/Game/MyGame.uproject /Game/Maps/Arena -game -RenderOffscreen -ResX=1280 -ResY=720 -unattended -nosplash -nosound -stdout -FullStdOutLogOutput
//                    -HarnessDo="1 shot start; 2 press W; 4 release W; 4 action /Game/Input/IA_Jump; 5 shot end" -HarnessOut="C:/Game/shots"
//
// Steps: shot NAME | press KEY | release KEY (names of EKeys: W, SpaceBar, LeftMouseButton ...) | look DX DY | action ASSETPATH [X Y] (Enhanced Input, one tick) | exec CONSOLE COMMAND
// Build.cs, PrivateDependencyModuleNames: "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput".
//
// Checked against pages of the 5.9 documentation: InjectInputForAction, FInputKeyEventArgs::CreateSimulated, FScreenshotRequest::RequestScreenshot (names and order of parameters;
// the pages do not show default values, so the short calls below may need more arguments). From general knowledge, not checked: everything else.
#if !UE_BUILD_SHIPPING
#include "CoreMinimal.h"
#include "Containers/Ticker.h"
#include "Misc/CommandLine.h"
#include "Misc/CoreDelegates.h"
#include "Misc/OutputDevice.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Engine/Engine.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "UnrealClient.h"
#include "InputCoreTypes.h"
#include "InputAction.h"
#include "EnhancedInputSubsystems.h"

struct FUnrealHarness : FOutputDevice
{
	struct FStep { double At; FString Verb; FString Rest; };
	TArray<FStep> Steps; FString Out; double Clock = 0; int32 Errors = 0; int32 Next = 0;

	// every error in the log counts: this is what the exit code is made of
	virtual void Serialize(const TCHAR* Text, ELogVerbosity::Type Level, const FName& Category) override { if (Level == ELogVerbosity::Error || Level == ELogVerbosity::Fatal) Errors++; }

	bool Start()
	{
		FString Text; if (!FParse::Value(FCommandLine::Get(), TEXT("-HarnessDo="), Text)) return false;
		if (!FParse::Value(FCommandLine::Get(), TEXT("-HarnessOut="), Out)) Out = FPaths::ProjectSavedDir() / TEXT("Harness");
		TArray<FString> Parts; Text.ParseIntoArray(Parts, TEXT(";"));
		for (FString P : Parts) { P.TrimStartAndEndInline(); FString T, V, R; if (!P.Split(TEXT(" "), &T, &V)) continue; FString W; if (V.Split(TEXT(" "), &W, &R)) V = W; Steps.Add({ FCString::Atod(*T), V, R }); }
		Steps.StableSort([](const FStep& A, const FStep& B) { return A.At < B.At; });
		GLog->AddOutputDevice(this); FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateRaw(this, &FUnrealHarness::Tick)); return true;
	}

	static APlayerController* Player() { for (const FWorldContext& C : GEngine->GetWorldContexts()) if (C.World() && C.World()->IsGameWorld()) return C.World()->GetFirstPlayerController(); return nullptr; }

	bool Tick(float Dt)
	{
		APlayerController* PC = Player(); if (!PC || !PC->GetPawn()) return true;                      // the clock starts when somebody can play
		Clock += Dt;
		while (Next < Steps.Num() && Steps[Next].At <= Clock) Do(PC, Steps[Next++]);
		if (Next >= Steps.Num() && Clock > (Steps.Num() ? Steps.Last().At : 0) + 0.5)                     // half a second, so that the last picture is written
		{
			UE_LOG(LogTemp, Display, TEXT("HARNESS end: %d errors"), Errors); FPlatformMisc::RequestExitWithStatus(false, Errors ? 1 : 0); return false;
		}
		return true;
	}

	void Do(APlayerController* PC, const FStep& S)
	{
		UE_LOG(LogTemp, Display, TEXT("HARNESS %.2f %s %s"), Clock, *S.Verb, *S.Rest);
		if (S.Verb == TEXT("shot")) FScreenshotRequest::RequestScreenshot(Out / S.Rest + TEXT(".png"), /*bShowUI*/ true, /*bAddFilenameSuffix*/ false);
		else if (S.Verb == TEXT("press") || S.Verb == TEXT("release"))
			PC->InputKey(FInputKeyEventArgs::CreateSimulated(FKey(*S.Rest), S.Verb == TEXT("press") ? IE_Pressed : IE_Released, 1.f));
		else if (S.Verb == TEXT("look")) { FString X, Y; S.Rest.Split(TEXT(" "), &X, &Y); PC->AddYawInput(FCString::Atof(*X)); PC->AddPitchInput(FCString::Atof(*Y)); }
		else if (S.Verb == TEXT("action"))                                                             // goes through modifiers and triggers "as if the input had come through ... FKeys" (API page)
		{
			TArray<FString> A; S.Rest.ParseIntoArrayWS(A); const UInputAction* Action = A.Num() ? LoadObject<UInputAction>(nullptr, *A[0]) : nullptr;
			auto* Sub = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer());
			if (!Action || !Sub) { UE_LOG(LogTemp, Error, TEXT("HARNESS no action %s"), *S.Rest); return; }
			FInputActionValue V = A.Num() >= 3 ? FInputActionValue(FVector2D(FCString::Atod(*A[1]), FCString::Atod(*A[2]))) : FInputActionValue(true);
			Sub->InjectInputForAction(Action, V, {}, {});
		}
		else if (S.Verb == TEXT("exec")) PC->ConsoleCommand(S.Rest);                                   // for example: exec stat unit   exec CsvProfile Start
		else UE_LOG(LogTemp, Error, TEXT("HARNESS unknown step %s"), *S.Verb);
	}
};

static FUnrealHarness GHarness;
static FDelayedAutoRegisterHelper GHarnessStart(EDelayedRegisterRunPhase::EndOfEngineInit, [] { GHarness.Start(); });
#endif
