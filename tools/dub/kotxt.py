def read(path):
    ps=[];cur=None
    for l in open(path,encoding='utf-8'):
        l=l.rstrip('\n')
        if not l or l.startswith('#'): continue
        if l[:1]=='P' and l[1:3].isdigit() and len(l.split())==2:
            cur={'id':l.split()[0],'spk':l.split()[1],'cues':[]}; ps.append(cur)
        else: cur['cues'].append(l.replace(' / ','\n'))
    return ps
