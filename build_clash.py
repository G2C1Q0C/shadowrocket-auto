"""Export policy-free Mihomo classical providers from the validated SR profile."""
import ipaddress
import json
from pathlib import Path
from build import rule, NODE, is_reject

def export(source, dest):
    lines=source.read_text(encoding='utf-8-sig').splitlines()
    start=lines.index('[Rule]')
    end=next((i for i in range(start+1,len(lines)) if lines[i].startswith('[')),len(lines))
    groups={'clash_ads':[], 'clash_google':[]}
    for line in lines[start+1:end]:
        r=rule(line)
        if not r: continue
        t,v,p,opts=r
        name='clash_ads' if is_reject(p) else 'clash_google' if p==NODE else None
        if not name: continue
        if t in ('IP-CIDR','IP-CIDR6'):
            net=ipaddress.ip_network(v,strict=False)
            t='IP-CIDR6' if net.version==6 else 'IP-CIDR'
            v=str(net)
        elif t not in ('DOMAIN','DOMAIN-SUFFIX','DOMAIN-KEYWORD'):
            raise ValueError(f'Unsupported Mihomo provider rule: {line}')
        if any(x not in ('extended-matching','pre-matching','no-resolve') for x in opts):
            raise ValueError(f'Unknown option: {line}')
        groups[name].append(','.join([t,v]+(['no-resolve'] if 'no-resolve' in opts and t.startswith('IP-CIDR') else [])))
    if len(groups['clash_ads'])<40000 or 'DOMAIN-KEYWORD,google' not in groups['clash_google']:
        raise ValueError('Incomplete provider export')
    for name, rules in groups.items():
        out=list(dict.fromkeys(rules))
        (dest/(name+'.yaml')).write_text('payload:\n'+''.join('  - '+json.dumps(r,ensure_ascii=False)+'\n' for r in out),encoding='utf-8')
        print(f'{name}: {len(rules)} source entries, {len(out)} unique entries')
if __name__=='__main__':
    export(Path('public/sr_google.conf'),Path('public'))
