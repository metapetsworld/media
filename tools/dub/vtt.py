import re
def ts(s):
    h,m,r=s.split(':'); return int(h)*3600+int(m)*60+float(r)
def read(path):
    txt=open(path,encoding='utf-8').read()
    out=[]
    for a,b,t in re.findall(r'(\d\d:\d\d:\d\d\.\d+) --> (\d\d:\d\d:\d\d\.\d+)[^\n]*\n(.*?)(?=\n\n|\Z)',txt,re.S):
        out.append([ts(a),ts(b),t.strip()])
    return out
