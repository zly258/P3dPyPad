import argparse, sys,os,time,traceback,json
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding='utf-8')
ROOT=None
def collect():
    items=[]
    for cat in sorted(os.listdir(ROOT)):
        d=os.path.join(ROOT,cat)
        if not os.path.isdir(d): continue
        for f in sorted(os.listdir(d)):
            if f.endswith('.py'): items.append((cat,f,os.path.join(d,f)))
    return items
def worker(paths):
    from plant3d_manifold.runner.sandbox import run_script_in_sandbox
    out=[]
    for cat,f,p in paths:
        t=time.time()
        try:
            s,name,shapes=run_script_in_sandbox(p)
            out.append((cat,f,'PASS',len(shapes),len(s.ports),int((time.time()-t)*1000),''))
        except Exception as e:
            out.append((cat,f,'FAIL',0,0,int((time.time()-t)*1000),'%s: %s'%(type(e).__name__,e)))
    return out
if __name__=='__main__':
    ap=argparse.ArgumentParser(description='Batch-run extracted vendor scripts in the plant3d_manifold sandbox')
    ap.add_argument('--root',required=True,help='extracted scripts root (category folders)')
    ap.add_argument('--out',default=os.path.join(os.path.dirname(os.path.abspath(__file__)),'_vendor_batch_results.json'))
    args=ap.parse_args()
    ROOT=args.root
    items=collect()
    print('total',len(items),flush=True)
    from concurrent.futures import ProcessPoolExecutor
    chunks=[items[i::12] for i in range(12)]
    results=[]
    with ProcessPoolExecutor(max_workers=12) as ex:
        for r in ex.map(worker,chunks):
            results.extend(r)
            print('  chunk done, so far',len(results),flush=True)
    ok=[r for r in results if r[2]=='PASS']
    bad=[r for r in results if r[2]!='PASS']
    json.dump(results,open(args.out,'w',encoding='utf-8'),ensure_ascii=False)
    print('PASS %d / %d, FAIL %d'%(len(ok),len(results),len(bad)),flush=True)
    import collections
    c=collections.Counter(r[6].split(':')[0] for r in bad)
    for k,v in c.most_common(): print('  %3d %s'%(v,k),flush=True)
    for r in bad[:40]: print('   ',r[1],'|',r[6][:90],flush=True)
