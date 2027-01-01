"""Build a customized Shadowrocket profile from the upstream public profile."""
import argparse, pathlib, re, urllib.request

UPSTREAM = 'https://johnshall.github.io/Shadowrocket-ADBlock-Rules-Forever/sr_cnip_ad.conf'
NODE = 'SSR-美国6中转'
SUFFIXES = ('gstatic.com','youtube.com','ytimg.com','youtu.be','ggpht.com','g.co','gmail.com','blogspot.com','goog','gvt1.com','gvt2.com','gvt3.com','1e100.net','youtube-nocookie.com','youtubeeducation.com','ampproject.org')

# Google services without "google" in the hostname. Avoid shared cloud suffixes.
SERVICE_SUFFIXES = (
    'blogger.com',
    'gvt0.com',
    'goo.gl',
    'forms.gle',
    'android.com',
    'recaptcha.net',
    'yt.be',
    'chrome.com',
    'deepmind.com',
    'waze.com',
    'fitbit.com',
)
SUFFIXES += SERVICE_SUFFIXES

# OpenAI-owned service domains; do not route entire shared third-party CDNs.
OPENAI_SUFFIXES = ('openai.com','chatgpt.com','oaistatic.com','oaiusercontent.com','oaistatsig.com','openaimerge.com','chat.com','sora.com')

AWAVENUE_URL = 'https://raw.githubusercontent.com/TG-Twilight/AWAvenue-Ads-Rule/main/Filters/AWAvenue-Ads-Rule-Adblock-Only.Ads.txt'

def fetch_awavenue():
    req=urllib.request.Request(AWAVENUE_URL,headers={'User-Agent':'shadowrocket-auto-rule-builder'})
    with urllib.request.urlopen(req,timeout=60) as response:
        text=response.read(2_000_001).decode('utf-8-sig')
    if len(text)>2_000_000: raise ValueError('AWAvenue list unexpectedly large')
    domains=[]
    for raw in text.splitlines():
        line=raw.strip()
        # Import only plain Adblock domain rules. Skip exceptions, URL/path rules,
        # options, cosmetic rules and other syntax that cannot be represented safely.
        m=re.fullmatch(r'\|\|([A-Za-z0-9.-]+)\^',line)
        if not m: continue
        host=m.group(1).lower().rstrip('.')
        if '..' in host or host.startswith('.') or host.endswith('.') or len(host)>253: continue
        if not all(part and len(part)<=63 and re.fullmatch(r'[a-z0-9](?:[a-z0-9-]*[a-z0-9])?',part) for part in host.split('.')): continue
        domains.append(host)
    domains=list(dict.fromkeys(domains))
    if len(domains)<500: raise ValueError(f'AWAvenue Only.Ads list unexpectedly small: {len(domains)}')
    return domains

def rule(line):
    s = line.strip()
    if not s or s.startswith(('#',';','[')): return None
    f = [v.strip() for v in re.split(r'\s+(?://|#)', s, maxsplit=1)[0].split(',')]
    if len(f) < 2: raise ValueError(f'Invalid rule: {line}')
    if f[0].upper() == 'FINAL': return ('FINAL','',f[1],f[2:])
    if len(f) < 3: raise ValueError(f'Invalid rule: {line}')
    return (f[0].upper(),f[1],f[2],f[3:])

def google(t,v):
    v=v.lower().rstrip('.')
    return (t.startswith('DOMAIN') and ('google' in v or any(v==x or v.endswith('.'+x) for x in (*SUFFIXES,*OPENAI_SUFFIXES)))) or (t=='IP-CIDR' and v=='74.125.0.0/16')

# Shadowrocket Map Local must be reachable; Clash exports only REJECT rules.
WEIBO_AD_HOSTS = ('biz.weibo.com','adimg.uve.weibo.com','adstrategy.biz.weibo.com','datacollection.uve.weibo.com','sdkapp.uve.weibo.com')
SR_MAP_LOCAL_HOSTS = ('bootpreload.uve.weibo.com','bootrealtime.uve.weibo.com')

def is_reject(p): return p.upper().startswith('REJECT')

def build(src,url,strict=False):
    lines=src.splitlines(); start=lines.index('[Rule]'); end=next((i for i in range(start+1,len(lines)) if lines[i].startswith('[')),len(lines))
    body=lines[start+1:end]; parsed=[rule(l) for l in body]; rejects=[l for l,r in zip(body,parsed) if r and is_reject(r[2])]; awa_domains=fetch_awavenue()
    if len(rejects)<40000: raise ValueError('Upstream unexpectedly contains fewer than 40,000 reject rules')
    active=[r for r in parsed if r]
    if [(r[0],r[1].upper(),r[2].upper()) for r in active[-2:]] != [('GEOIP','CN','DIRECT'),('FINAL','','PROXY')]: raise ValueError('Upstream routing tail changed; manual review required')
    custom=[f'DOMAIN-KEYWORD,google,{NODE},extended-matching']+[f'DOMAIN-SUFFIX,{x},{NODE},extended-matching' for x in (*SUFFIXES,*OPENAI_SUFFIXES)]
    moved=[]; keep=[]
    for l,r in zip(body,parsed):
        if r and r[0] in ('GEOIP','FINAL'): continue
        if r and google(r[0],r[1]) and (r[2].upper()=='PROXY' or r[2]==NODE):
            if r[0]=='IP-CIDR': moved.append(','.join([r[0],r[1],NODE,*r[3]]))
            continue
        if strict and r and is_reject(r[2]): continue
        keep.append(l)
    existing_reject_domains={r[1].lower() for r in parsed if r and is_reject(r[2]) and r[0] in ('DOMAIN','DOMAIN-SUFFIX')}
    awa_rules=[f'DOMAIN-SUFFIX,{d},REJECT' for d in awa_domains if d not in existing_reject_domains]
    # Keep required Weibo hosts blocked even when upstream lists change.
    covered = existing_reject_domains.union(awa_domains)
    awa_rules.extend(f'DOMAIN,{h},REJECT' for h in WEIBO_AD_HOSTS if h not in covered)
    google_block=['','# Custom Google and OpenAI routing (after reject rules)',*custom,*dict.fromkeys(moved)]
    tail=[l for l,r in zip(body,parsed) if r and r[0] in ('GEOIP','FINAL')]
    if strict: newbody=['# All upstream reject rules take priority',*rejects,*awa_rules,*google_block,'',*keep,*tail]
    else: newbody=[*keep,*awa_rules,*google_block,*tail]
    newbody=['# Exact Shadowrocket Map Local exceptions',*[f'DOMAIN,{h},DIRECT' for h in SR_MAP_LOCAL_HOSTS],*newbody]
    newbody=['# Tailscale direct routing','DOMAIN-SUFFIX,tailscale.com,DIRECT','DOMAIN-SUFFIX,tailscale.io,DIRECT','DOMAIN-SUFFIX,ts.net,DIRECT','IP-CIDR,100.64.0.0/10,DIRECT,no-resolve','IP-CIDR6,fd7a:115c:a1e0::/48,DIRECT,no-resolve',*newbody]
    header=lines[:start]; indexes=[i for i,l in enumerate(header) if re.match(r'^\s*#?\s*update-url\s*=',l,re.I)]
    if len(indexes)>1: raise ValueError('Multiple update-url entries in source')
    if indexes: header[indexes[0]]='update-url = '+url
    else:
        general=header.index('[General]')
        header.insert(general+1,'update-url = '+url)
    # Google routing does not require TLS interception. Remove the legacy redirect
    # together with its MITM hosts, while preserving unrelated upstream settings.
    suffix=[]; section=''
    for line in lines[end:]:
        if line.strip().startswith('['): section=line.strip().lower()
        if section=='[url rewrite]' and line.strip()==r'^https?://(www.)?(g|google)\.cn https://www.google.com 302':
            continue
        if section=='[mitm]' and re.match(r'^\s*hostname\s*=',line,re.I):
            hosts=[h.strip() for h in line.split('=',1)[1].split(',')]
            hosts=[h for h in hosts if h.lower() not in ('*.google.cn','*.googlevideo.com')]
            if not hosts: continue
            line='hostname = '+', '.join(hosts)
        suffix.append(line)
    final='\n'.join([*header,'[Rule]',*newbody,*suffix])+'\n'
    out_rules=[r for l in newbody if (r:=rule(l))]
    out_rejects=[r for r in out_rules if is_reject(r[2])]
    original_rejects=[r for r in active if is_reject(r[2])]
    assert out_rejects[:len(original_rejects)] == original_rejects, 'Original reject rules altered or reordered'
    assert len(out_rejects)==len(original_rejects)+len(awa_rules), 'AWAvenue rules missing or duplicated'
    last_reject=max(j for j,q in enumerate(out_rules) if is_reject(q[2]))
    assert all(i>last_reject for i,r in enumerate(out_rules) if r[2]==NODE)
    def match(host):
        for t,v,p,_ in out_rules:
            v=v.lower()
            if (t=='DOMAIN-SUFFIX' and (host==v or host.endswith('.'+v))) or (t=='DOMAIN' and host==v) or (t=='DOMAIN-KEYWORD' and v in host): return p
        return 'UNRESOLVED'
    for host in ('gemini.google.com','generativelanguage.googleapis.com','www.gstatic.com','youtube.com','gmail.com','chatgpt.com','api.openai.com','auth.openai.com','ws.chatgpt.com','cdn.oaistatic.com','files.oaiusercontent.com','chat.com','sora.com','cdn.openaimerge.com','rr1.googlevideo.com',*SERVICE_SUFFIXES):
        assert match(host)==NODE, (host,match(host))
    for host in ('google-analytics.com','googlesyndication.com','partnerad.l.google.com','pagead.l.google.com','doubleclick.net'):
        assert is_reject(match(host)), (host,match(host))
    for host in WEIBO_AD_HOSTS:
        assert is_reject(match(host)), (host,match(host))
    for host in (*SR_MAP_LOCAL_HOSTS,'login.tailscale.com','tailscale.io','example.ts.net'):
        assert match(host)=='DIRECT', (host,match(host))
    print(f'Validated: {len(active)} original rules, {len(out_rules)} output rules, {len(rejects)} unchanged original reject entries, {len(awa_rules)} added AWAvenue and local rules. Static domain tests passed.')
    return final

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=pathlib.Path);p.add_argument('--url',required=True);p.add_argument('--output',type=pathlib.Path,default=pathlib.Path('public/sr_google.conf'));p.add_argument('--strict-ads',action='store_true');a=p.parse_args()
    if not a.url.startswith('https://'): p.error('--url must be HTTPS')
    if a.source: src=a.source.read_text(encoding='utf-8-sig')
    else:
        with urllib.request.urlopen(UPSTREAM,timeout=90) as response: src=response.read(15_000_001).decode('utf-8-sig')
        if len(src)>15_000_000: raise ValueError('Upstream file too large')
    output=build(src,a.url,a.strict_ads);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(output,encoding='utf-8')
if __name__=='__main__': main()
