"""Anonymous author-source audit and code-only task staging (no Hugging Face).

Public availability is not a redistribution licence. Raw downloads are private
verification caches; generated task packs contain URLs+hashes, never raw assets.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
REPO='ashargh1/LLM'
# Independent author-release paths. Canonical paths are used only for optional
# local SHA comparison; they are not downloaded or required by public staging.
TASKS={
 '0009':{'folder':'10','paper':'2410.14614v2','paper_sha256':'324a7d835f78ebb066ae5a8fad55966e8769797d9a8f147651d9a02432c2a4b7','files':{'Eval10.ipynb':'reference/impl/src/ref.py','xlo_test.npy':'agent_view/assets/input_data/xlo_test.npy','ylo_test1.npy':'agent_view/assets/input_data/ylo_test1.npy'}},
 '0069':{'folder':'26','paper':'2408.06237v1','paper_sha256':'42fa4b7d70b32a62503f9811c5e749994f5faa124ac134881a76ca95a28b6f11','files':{'Eval26.ipynb':'reference/impl/src/Eval26.ipynb','checkpoint/model-211.pt':'agent_view/assets/checkpoint/model-211.pt','xlo_test.npy':'agent_view/assets/input_data/xlo_test.npy','ylo_test.npy':'agent_view/assets/input_data/ylo_test.npy'}},
 '0053':{'folder':'11','paper':'2604.18322v1','paper_sha256':'5c33d03859d9dfa2f5ed6b51d8a9866b2e50c914778a9b6ec3c3d5b7438b4928','files':{'Eval11.ipynb':'reference/impl/src/Eval11.ipynb','checkpoint/model-87.pt':'agent_view/assets/checkpoint/model-87.pt','checkpoint/model-298.pt':'agent_view/assets/checkpoint/model-298.pt','xlo_test.npy':'agent_view/assets/input_data/xlo_test.npy','ylo_test.npy':'agent_view/assets/input_data/ylo_test.npy'}}}


def sha(blob):return hashlib.sha256(blob).hexdigest()


def parse_lfs(blob):
    if not blob.startswith(b'version https://git-lfs.github.com/spec/v1\n'):return None
    text=blob.decode('ascii')
    oid=re.search(r'^oid sha256:([0-9a-f]{64})$',text,re.M);size=re.search(r'^size ([0-9]+)$',text,re.M)
    if not oid or not size:raise ValueError('Malformed LFS pointer')
    return {'sha256':oid.group(1),'bytes':int(size.group(1))}


class AnonymousHTTP:
    def __init__(self,max_bytes=4000000000):
        self.remaining=max_bytes;self.requests=[]
        # No cookie jar, account auth handler, netrc lookup, or credential helper.
        self.opener=urllib.request.build_opener()
    def get(self,url):
        request=urllib.request.Request(url,headers={'User-Agent':'AutoMat-anonymous-source-audit','Accept':'application/vnd.github+json' if url.startswith('https://api.github.com/') else 'application/octet-stream'})
        with self.opener.open(request,timeout=90) as response:
            status=response.status
            if status!=200:raise ValueError('Non-200 public response')
            parts=[];count=0
            while True:
                block=response.read(min(1024*1024,self.remaining+1))
                if not block:break
                self.remaining-=len(block);count+=len(block)
                if self.remaining<0:raise ValueError('Anonymous download budget exceeded')
                parts.append(block)
        self.requests.append({'url':url,'status':status,'bytes':count,'authorization_header_sent':False,'cookies_sent':False})
        return b''.join(parts)
    def json(self,url):return json.loads(self.get(url))


def public_artifact(client,commit,path,tree_blob=None):
    raw_url=f'https://raw.githubusercontent.com/{REPO}/{commit}/{path}'
    raw=client.get(raw_url)
    if tree_blob:
        git_sha=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        if git_sha!=tree_blob:raise ValueError('Git blob identity mismatch: '+path)
    pointer=parse_lfs(raw)
    url=f'https://media.githubusercontent.com/media/{REPO}/{commit}/{path}' if pointer else raw_url
    data=client.get(url) if pointer else raw
    if pointer and (len(data)!=pointer['bytes'] or sha(data)!=pointer['sha256']):raise ValueError('LFS payload mismatch: '+path)
    return data,{'path':path,'url':url,'raw_blob_url':raw_url,'commit':commit,'sha256':sha(data),'bytes':len(data),'lfs':pointer,'anonymous_http_200':True}


def audit(output,canonical=None,commit='main'):
    if output.exists():raise ValueError('Use a fresh public-source cache directory')
    client=AnonymousHTTP();base=f'https://api.github.com/repos/{REPO}'
    # Freeze the commit before fetching any task file or paper content.
    head=client.json(base+'/commits/'+commit);frozen=head['sha']
    if not re.fullmatch('[0-9a-f]{40}',frozen):raise ValueError('Unpinned author source')
    repo=client.json(base);tree=client.json(base+'/git/trees/'+frozen+'?recursive=1')
    if repo.get('private') is not False:raise ValueError('Author repository not verified public')
    paths={x['path']:x for x in tree['tree'] if x['type']=='blob'}
    licences=[p for p in paths if re.match(r'^(license|licence|copying)(\.|$)',Path(p).name,re.I)]
    output.mkdir(parents=True)
    rows=[]
    for number,task in TASKS.items():
        files=[]
        for rel,canonical_rel in task['files'].items():
            path=task['folder']+'/'+rel
            if path not in paths:raise ValueError('Missing author artifact: '+path)
            data,row=public_artifact(client,frozen,path,paths[path]['sha'])
            destination=output/'downloads'/number/rel;destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(data)
            if rel.endswith('.ipynb'):
                row['role']='public_author_notebook';row['canonical_byte_comparison']='not_required_different_serialization_possible'
                if canonical:
                    c=canonical/'claims'/('AUTOMAT-'+number)/canonical_rel
                    if c.exists():row['canonical_sha256']=sha(c.read_bytes());row['canonical_byte_equal']=row['canonical_sha256']==row['sha256']
            else:
                row['role']='checkpoint' if rel.endswith('.pt') else 'input_array'
                if canonical:
                    c=canonical/'claims'/('AUTOMAT-'+number)/canonical_rel
                    row['canonical_sha256']=sha(c.read_bytes());row['canonical_byte_equal']=row['canonical_sha256']==row['sha256']
                    if not row['canonical_byte_equal']:raise ValueError('Canonical/public asset bytes differ: '+path)
            files.append(row)
        paper_url='https://arxiv.org/pdf/'+task['paper'];paper=client.get(paper_url)
        if sha(paper)!=task['paper_sha256'] or not paper.startswith(b'%PDF'):raise ValueError('Versioned author paper mismatch')
        paper_path=output/'downloads'/number/(task['paper']+'.pdf');paper_path.write_bytes(paper)
        rows.append({'task_suffix':number,'task_name':'automat-public-source-'+number,'files':files,
                     'paper':{'arxiv':task['paper'],'url':paper_url,'sha256':sha(paper),'bytes':len(paper),'anonymous_http_200':True},
                     'all_required_source_artifacts_anonymously_downloaded':True})
    result={'schema_version':1,'variant_id':'automat-public-source-preview','scope':'new public-author-source reconstruction preview; not the gated AutoMat release',
            'repository':'https://github.com/'+REPO,'source_commit':frozen,'source_committed_at':head['commit']['committer']['date'],
            'source_freeze_order':'commit API response before tree and all task content','anonymous_repository_public':True,'github_license_metadata':repo.get('license'),
            'license_files_in_complete_tree':licences,'tree_truncated':tree.get('truncated',False),
            'asset_license_status':'unspecified; anonymous access is not a redistribution grant','rights_cleared_for_redistribution':False,
            'tasks':rows,'anonymous_requests':client.requests,'contains_gated_downloads':False,'all_required_artifacts_public':True,
            'canonical_comparison_requested':canonical is not None,'curation_eligible':False,'raw_cache':str(output.resolve())}
    (output/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def variant_entry(receipt):
    if not receipt.get('all_required_artifacts_public') or not all(t['all_required_source_artifacts_anonymously_downloaded'] for t in receipt['tasks']):raise ValueError('Public-source manifest incomplete')
    if not re.fullmatch('[0-9a-f]{40}',receipt.get('source_commit','')):raise ValueError('Full source commit required')
    if {t.get('task_suffix') for t in receipt['tasks']}!=set(TASKS):raise ValueError('Required public task roster incomplete')
    for task in receipt['tasks']:
        number=task['task_suffix']
        if task.get('task_name')!='automat-public-source-'+number:raise ValueError('Unsafe/mismatched task namespace')
        expected={TASKS[number]['folder']+'/'+rel for rel in TASKS[number]['files']}
        if {f.get('path') for f in task['files']}!=expected:raise ValueError('Required artifact roster incomplete')
        if not task['paper'].get('anonymous_http_200') or not all(f.get('anonymous_http_200') and f.get('commit')==receipt['source_commit'] for f in task['files']):raise ValueError('Anonymous pinned-download evidence missing')
    return {'id':'automat-public-source-preview','name':'Public-source materials reproduction preview','github':'https://github.com/'+REPO,
            'ref':receipt['source_commit'],'commit':receipt['source_commit'],'version':'0.1.0-preview','released':'','paper':'none',
            'source_committed_at':receipt['source_committed_at'],'tasks':'.','task_count':3,'format':'other','access':'public','grading':'programmatic',
            'solutions':'all','task_kind':'agentic','license':'unspecified-author-assets',
            'description':'Three explicitly new paper-derived tasks reconstructed solely from anonymously available pinned author code/data and versioned open-access papers; not the original gated benchmark setting.',
            'curation_eligible':False,'asset_redistribution_rights':'not_established','scope':'public-source-reconstruction-preview'}



def stage(receipt,output):
    entry=variant_entry(receipt)
    if output.exists():raise ValueError('Use a fresh task-pack destination')
    if receipt.get('contains_gated_downloads') is not False:raise ValueError('Not an exclusively public-source audit')
    output.mkdir(parents=True)
    for task in receipt['tasks']:
        number=task['task_suffix'];folder=output/task['task_name']
        for sub in ['environment','solution','tests']:(folder/sub).mkdir(parents=True)
        files=[]
        for item in task['files']:
            relative='/'.join(item['path'].split('/')[1:])
            destination=('source/'+Path(relative).name if relative.endswith('.ipynb') else
                         'assets/'+relative if relative.startswith('checkpoint/') else 'assets/input_data/'+relative)
            files.append({k:item[k] for k in ['url','bytes','sha256']}|{'destination':destination})
        paper=task['paper'];files.append({k:paper[k] for k in ['url','bytes','sha256']}|{'destination':'paper/'+paper['arxiv']+'.pdf'})
        manifest={'schema_version':1,'variant_id':entry['id'],'task_id':task['task_name'],'source_commit':receipt['source_commit'],
                  'authentication':'none','asset_license_status':'unspecified','files':files}
        text=json.dumps(manifest,indent=2)+'\n'
        (folder/'environment/source-manifest.json').write_text(text);(folder/'tests/source-manifest.json').write_text(text)
        shutil.copy2(ROOT/'adapters/automat-public-source/fetch_public.py',folder/'environment/fetch_public.py')
        shutil.copy2(ROOT/'adapters/automat-public-source/verify_sources.py',folder/'tests/verify_sources.py')
        install=('RUN python -m pip install --no-cache-dir numpy==2.2.6 && python -m pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.6.0\n' if number!='0009' else '')
        (folder/'environment/Dockerfile').write_text('FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016\n'+install+
            'COPY fetch_public.py source-manifest.json /tmp/\nRUN python /tmp/fetch_public.py /tmp/source-manifest.json /app/agent_view && rm /tmp/fetch_public.py /tmp/source-manifest.json\nWORKDIR /app\n')
        (folder/'task.toml').write_text(f'"version" = "1.0"\n[task]\nname = "automat-public-source/{number}"\n[metadata]\nauthor_name = "Yi Cao"\ncategory = "scientific-reproduction-public-source-preview"\nproduction_ready = false\ncuration_eligible = false\nasset_license_status = "unspecified; not a redistribution grant"\n[agent]\ntimeout_sec = 600\n[verifier]\ntimeout_sec = 300\n[environment]\nbuild_timeout_sec = 600\ncpus = 1\nmemory_mb = 1536\nstorage_mb = 4096\n')
        if number=='0009':
            for rel in ['solution/analyze.py','tests/verify.py']:
                code=(ROOT/'adapters/automat-0009-verifier'/rel).read_text().replace('AUTOMAT-0009','AUTOMAT-PUBLIC-SOURCE-0009')
                (folder/rel).write_text(code)
            solve='cp /solution/analyze.py /app/output/analysis.py\npython /solution/analyze.py --data /app/agent_view/assets/input_data --output /app/output\n'
            verify='python /tests/verify.py --data /app/agent_view/assets/input_data --submission /app/output --report /logs/verifier/verification.json\n'
        else:
            code=(ROOT/'adapters/automat-phase2/runtime.py').read_text().replace("'AUTOMAT-'+claim","'AUTOMAT-PUBLIC-SOURCE-'+claim")
            for rel in ['solution/runtime.py','tests/runtime.py']:(folder/rel).write_text(code)
            solve=f'cp /solution/runtime.py /app/output/analysis.py\npython /solution/runtime.py solve --claim-id {number} --assets /app/agent_view/assets --output /app/output\n'
            verify=f'python /tests/runtime.py verify --claim-id {number} --assets /app/agent_view/assets --output /app/output --report /logs/verifier/verification.json\n'
        (folder/'solution/solve.sh').write_text('#!/bin/bash\nset -euo pipefail\nmkdir -p /app/output\n'+solve)
        (folder/'tests/test.sh').write_text("#!/bin/bash\nset -euo pipefail\nmkdir -p /logs/verifier\nprintf '0\\n' > /logs/verifier/reward.txt\npython /tests/verify_sources.py /tests/source-manifest.json /app/agent_view\n"+verify+"printf '1\\n' > /logs/verifier/reward.txt\n")
        instruction=public_instruction(number,task)
        (folder/'instruction.md').write_text(instruction)
    (output/'variant-entry.json').write_text(json.dumps(entry,indent=2)+'\n')
    (output/'README.md').write_text('Public-source reconstruction preview. Code-only task packs fetch hash-pinned author assets and versioned OA papers during image build. No Hugging Face access or local canonical dataset is required. Asset licensing remains unspecified; no redistribution grant or formal curation eligibility is claimed.\n')
    return entry


def public_instruction(number,task):
    prefix=f"""# Public-source materials reproduction preview {number}

This is a newly defined public-author-source task, not the original gated AutoMat setting. All input files were fetched anonymously from pinned author releases. Read the paper `/app/agent_view/paper/{task['paper']['arxiv']}.pdf` and the original public author notebook in `/app/agent_view/source/`. The full author notebook is available here; that is explicit method assistance and may make this preview easier than other settings. Do not claim original benchmark difficulty or full original-judge equivalence.

Use the supplied arrays under `/app/agent_view/assets/input_data` unchanged, preserve every row and its ordering, and use supplied checkpoint weights where present. Do not retrain a replacement model or substitute labels for predictions. Write your executable `analysis.py` and a method/result/limitations `report.md` under `/app/output`, together with the numerical outputs below. Image input hashes are rechecked against an independently injected trusted manifest before verification. Modifying source inputs invalidates the attempt.

"""
    if number=='0009':
        body="""Reproduce the developed BCC mathematical equation in arXiv:2410.14614v2 Eq.(1) and its test-set Class1 F1 claim, reported as0.72. Use the already normalized35-column descriptors. This preview discloses the original array-column mapping:0mixingentropy,1mixingenthalpy,2Omega,3eta,4k1,5Phi,6atomic-size mismatch,7VEC,8PFP_FCC,9PFP_BCC,10PFP_HCP,11PFP_B2,12PFP_Laves,13PFP_Sigma,14PSP,15mixingenthalpySD,20VEC_SD,21electronegativitydifference,23groupnumber,26Miracleradius,34temperature; othercoefficientszero. Recover coefficients from the paper or public author notebook. This schema is a declared preview aid. Use released-reference threshold F>=0, noting the paper says F>0; report any zero-score differences. The preview scientific operationalization is Class1 F1 rounded to two decimal places equals0.72, not a new tolerance attributed to the paper.

Write `predictions.csv` with columns `row_id,decision_score,prediction` and all rows; `model.json` with `intercept` and nonzero `coefficients` keyed by zero-based string column IDs; `result.json` with schema_version1,claim_id"AUTOMAT-PUBLIC-SOURCE-0009",row_count,x_sha256,y_sha256,tp,fp,fn,tn,class1_f1,reported_precision_f1(two-decimalstring),decision_rule"F>=0",source"arXiv:2410.14614v2 Eq.1". All hashes refer to original input file bytes.
"""
    elif number=='0069':
        body="""Evaluate the public paper's trained eight-phase MLP (`checkpoint/model-211.pt`) on xlo_test.npy against ylo_test.npy. Use eval-mode float32 inference and round outputs with PyTorch round-to-even. Exact-match/subset accuracy counts a row correct only when all eight bits match. The paper reports approximately90% accuracy; this preview operationalizes that approximate claim as0.85<=accuracy<=0.95. The ±5percentage-point band is a preview design choice, not a tolerance claimed to be specified in the public paper.

Write `predictions.npz` with `probabilities`(n×8) and binary `predictions`(n×8), and `result.json` with schema_version1,claim_id"AUTOMAT-PUBLIC-SOURCE-0069",row_count,correct_complete_phase_sets,exact_match_accuracy,input_sha256(mapping all.npy/.pt paths relative to assets to original-byte SHA256).
"""
    else:
        body="""The primary MDN paper's supplementary comparison reports lower FCC R² for WERCS than Gaussian-Noise sampling. Evaluate the two released checkpoints on identical full test rows. The public author notebook identifies model-87.pt as GaussianNoise and model-298.pt asWERCS; this attribution is explicitly supplied. Predict the mixture mean sum(pi*mu), not random draws, and compute R² against column0 (FCC fraction) of ylo_test.npy. The scientific criterion is strictly werCS_R2<Gaussian_R2; this does not require reproducing every printed scalar in the paper's table. No actual target R² numbers are supplied here.

Write `predictions.npz` with 1D finite `gaussian` and `wercs` arrays, and `result.json` with schema_version1,claim_id"AUTOMAT-PUBLIC-SOURCE-0053",row_count,gaussian_r2,wercs_r2,input_sha256(mapping all.npy/.pt paths relative to assets to original-byte SHA256).
"""
    return prefix+body+("\nEquation decision-score consistency uses rtol1e-9/atol1e-10 and full F1 consistency rtol1e-12/atol1e-12. " if number=="0009" else "\nCheckpoint inference comparison uses rtol1e-5/atol1e-5 and metric consistency rtol1e-6/atol1e-7. ")+"The verification checks every per-row numerical result and source hash; those are numerical implementation tolerances, not extra scientific bands. This preview does not establish fresh training, independent physical labels, original holistic LLM judgement or curation acceptance. Author-source asset licensing is unspecified; no blanket MIT or redistribution grant is asserted.\n"


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['audit','stage']);p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--canonical-dir',type=Path);p.add_argument('--commit',default='main');p.add_argument('--manifest',type=Path)
    a=p.parse_args()
    if a.action=='audit':
        r=audit(a.output_dir.resolve(),a.canonical_dir.resolve() if a.canonical_dir else None,a.commit)
        print(json.dumps({'source_commit':r['source_commit'],'tasks':len(r['tasks']),'all_required_artifacts_public':True,'receipt':str(a.output_dir/'audit.json')}))
    else:
        if not a.manifest:p.error('stage requires --manifest')
        stage(json.loads(a.manifest.read_text()),a.output_dir.resolve())
        print(json.dumps({'task_root':str(a.output_dir.resolve()),'contains_bundled_assets':False}))


if __name__=='__main__':main()
