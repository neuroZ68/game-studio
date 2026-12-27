"""One page that plays a plan, to look at or to send: python animatic.py scene.json [out.html]
Without arguments it only renews the copy of cutscene.js inside animatic.html (after a change of the player; test_players.py says when that was forgotten).
Why a copy: a page opened as a file may not load a module that lies beside it, and one file is easier to send. Standard library only."""
import json,os,re,sys
HERE=os.path.dirname(os.path.abspath(__file__)); read=lambda p:open(p,encoding='utf8').read()
def page(plan):
    js=read(HERE+'/cutscene.js').replace('</script','<\\/script'); s=read(HERE+'/animatic.html'); d=json.dumps(plan,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    s=re.sub(r'(?s)(/\*player: [^\n]*\n).*?(/\*end player\*/)',lambda m:m[1]+js+m[2],s); return re.sub(r'(?s)/\*plan\*/.*?/\*end plan\*/',lambda m:'/*plan*/'+d+'/*end plan*/',s,count=1)
if __name__=='__main__':
    a=sys.argv[1:]; plan=json.loads(read(a[0] if a else HERE+'/../example.json')); out=(a[1] if len(a)>1 else os.path.splitext(os.path.basename(a[0]))[0]+'.html') if a else HERE+'/animatic.html'; s=page(plan); open(out,'w',encoding='utf8',newline='\n').write(s); print(out,f'{len(s)//1024} KB')
