"""The numbers of the shot. Every builder reads them, nobody types them again. Metres, seconds, z up."""
FPS,FRAMES,W,H,LENS=24,96,1920,804,40
OUT=1.9                                                     # second at which the lamp goes out; the window takes over
CUP=(.16,.02,0.)                                            # where the cup stands on the table (top at z 0)
LAMP=(-.42,.18,.46)                                         # bulb of the lamp, outside the picture
WINDOW=(.35,1.1,.75)                                        # middle of the window: the cold light comes from there
def ease(x): x=max(0.,min(1.,x)); return x*x*(3-2*x)
def lamp(t): return 1.-ease((t-OUT)/.12)
def camera(t): u=ease(t/4.); return (-.10+.14*u,-1.35+.22*u,.42),(.02+.05*u,.10,.10)      # place, and the point it looks at
def focus(t): return 1.42-.2*ease(t/4.)
def exposure(t): return 1.6*ease((t-OUT)/1.1)               # the eye opens in the dark
# stand-ins until a part has its builder: lower corner, upper corner, colour
BOXES={'table':[((-1.2,-.5,-.05),(1.2,.6,0.),(.16,.08,.04)),((.11,-.03,0.),(.21,.07,.10),(.6,.6,.56))],'wall':[((-2.,1.15,-.5),(2.,1.2,2.),(.10,.09,.08))]}
