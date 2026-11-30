"""Build a compact editable research review copy from current evidence receipts."""
from datetime import datetime
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'docs/automat'


def read(rel,default=None):
    p=D/rel
    return json.loads(p.read_text()) if p.exists() else default


def tex(value):
    table={'\\':r'\textbackslash{}','_':r'\_','%':r'\%','&':r'\&','#':r'\#','$':r'\$','{':r'\{','}':r'\}'}
    return ''.join(table.get(c,c) for c in str(value))


def main():
    campaign=read('phase2/run-receipt.json')
    original=read('judge-parity/results.json')
    hardened=read('judge-parity/hardened-results.json',{})
    hcases={c['id']:c for c in hardened.get('cases',[])}
    judge_rows=[]
    for c in original['cases']:
        old=(c.get('interpretation') or {}).get('overall_score',c['status'])
        h=hcases.get(c['id'],{})
        new=(h.get('interpretation') or {}).get('overall_score',h.get('status','pending'))
        judge_rows.append(' & '.join(map(tex,[{'corrupted_agent':'post-hoc tampered copy'}.get(c['role'], c['role']),old,new]))+r' \\')
    model_rows=[]
    for c in campaign['trials']:
        if c['agent']!='codex':continue
        times=c['agent_execution'];seconds=(datetime.fromisoformat(times['finished_at'])-datetime.fromisoformat(times['started_at'])).total_seconds()
        m=c['verification']['metrics']
        value=f"R2: {m['gaussian_r2']:.5f} > {m['wercs_r2']:.5f}" if c['task'].endswith('0053') else f"Exact phase-set accuracy: {m['exact_match_accuracy']:.5f}"
        model_rows.append(' & '.join(map(tex,[c['task'],value,f'{seconds:.1f} s',c['reward']]))+r' \\')
    body=r'''\documentclass[11pt]{article}
\usepackage[margin=0.85in]{geometry}
\usepackage[T1]{fontenc}
\usepackage{lmodern,booktabs,array,enumitem}
\usepackage[colorlinks=true,urlcolor=blue,linkcolor=blue]{hyperref}
\setlength{\parindent}{0pt}
\setlength{\parskip}{4pt}
\clubpenalty=10000\widowpenalty=10000
\setlist{nosep,leftmargin=*}
\title{Qualifying AutoMat Scientific Reproduction Tasks\\for Harbor-Master Curation}
\author{Yi Cao\\Internal evidence review with agent assistance}
\date{29 November 2026}
\begin{document}
\maketitle
\begin{center}\textbf{Research review copy. Not a submitted manuscript or a claim of index acceptance.}\end{center}
\begin{abstract}
Porting a scientific benchmark requires more than a runnable container. We separate numerical artifact portability, source-judge agreement, executable resource qualification, and index admission. Three selected numerical claims from related materials/ML papers have successful autonomous feasibility submissions; a fourth ice-analysis case retains an uncalibrated scientific criterion. Original and adapted predictions agree on all supplied rows in the qualified cases. A fixed original-judge panel grades three submissions and censors a fourth at its budget. Genuine Slurm training demonstrates timeout and checkpoint recovery, while recovered author code reveals an MSE/RMSE definition conflict that blocks an unproductive full run. Anonymous public-source reconstruction supplies an explicit alternative to gated provisioning. These are bounded feasibility and evaluation-validity findings, not a model-performance estimate or a completed conference submission.
\end{abstract}

\section{Question and qualification design}
AutoMat asks coding agents to reproduce claims in computational materials science~\cite{automat}. Harbor-Master curates executable tasks into an index~\cite{harbormaster}. Their interfaces differ: the source judge returns holistic 1--5 scores across five scientific dimensions, whereas a Harbor task emits an executable reward. A structured API result is not scientific success. An infrastructure failure is not evidence of task difficulty.

We fix upstream code/data revisions and submission artifacts before comparison. The paired unit for numerical portability is one source row or frozen submission, not a new model run. Oracle/no-op qualification precedes autonomous trials. Continuous source grades are retained; any binary threshold is auxiliary. Scientific criteria, numerical implementation tolerances, model budgets, known repairs, and error handling are stated separately. The source/adaptation protocol and receipts are under \texttt{docs/automat/} in the accompanying code package.

The current selection is a feasibility sample. It covers equation evaluation, checkpoint inference, ice post-processing, and a bounded source-training path. Several papers share authors and data lineage. This is neither a representative sample of 74 released claims nor a held-out generalization study.

\section{Numerical and autonomous feasibility}
The phase1 released-equation task 0009 gives Class-1 F1 $0.7167854828$, matching $0.72$ at the claim's precision. All 34,458 predictions match the unchanged source reference. One Codex submission passes in 238.5 seconds. Phase2 adds two further paper families; their actual autonomous results are below.

\begin{table}[ht]
\centering\small
\begin{tabular}{@{}p{1.55in}p{2.75in}rr@{}}
\toprule
Task & Numerical result & Agent time & Reward\\\midrule
'''+'\n'.join(model_rows)+r'''
\bottomrule
\end{tabular}
\caption{One fixed 600-second Codex attempt per task, agent version 0.170.0 and model gpt-6-astra. Times exclude setup. These two successes are cases, not success-rate estimates.}
\end{table}

Each phase2 task also passes three fresh-container oracle runs and rejects a no-op without a trial exception. Every source-reference prediction matches the adapted Torch computation. A distinct NumPy forward implementation checks all rows, input hashes and metrics. Both actual submitted analysis programs were also re-executed without credentials or network in fresh read-only containers: predictions, result JSON and report are byte-identical to their original successful outputs. The 0069 original criterion is complete eight-phase-set accuracy in $[0.85,0.95]$. The 0053 criterion is only that WERCS FCC $R^2$ is below Gaussian-Noise $R^2$ on the same 48,406 rows.

Repairs/assistance are disclosed: array descriptor meaning, checkpoint attribution where absent, correct paper identity, and explicit output schemas. The MDN paper table lists Gaussian $R^2=0.98$, while the checkpoint gives about $0.98704$ (normally rounding to $0.99$). We do not claim exact reproduction of that table scalar. The chosen relative-ordering criterion was fixed before numerical outcomes.

For ice task 0067, the source plots an offset intersection but supplies no extraction/tolerance rule. A declared first-crossing convention gives $0.35559$ GPa rather than approximately $0.30$ GPa. Its reward certifies evidence consistency only; the scientific claim remains uncalibrated.

\section{Source judge and execution isolation}
Four fixed 0009 submissions are replayed through the unchanged scientific evaluator and configured Opus 4.6 model. The original modern CLI also advertises unrelated tools/account connectors despite an allowed-tools setting. No forbidden external action is observed in these sessions. A separate exploratory variant restricts tools/MCP, enforces pre-execution hooks, and runs Bash in read-only, credential-free, network-disabled containers. It preserves the source model, prompt, rubric and artifacts; it changes the execution policy.

\begin{table}[ht]\centering
\begin{tabular}{@{}lrr@{}}\toprule
Frozen submission & Original score & Hardened score\\\midrule
'''+'\n'.join(judge_rows)+r'''
\bottomrule\end{tabular}
\caption{Ordinal source grades are retained. A timeout is unresolved, not an invented grade. Hardened scores are exploratory single draws after original outcomes were known, not a causal effect estimate. All planned sessions are terminal; ordinal differences are not a causal estimate of hardening.}
\end{table}

The original panel completes three grades (successful agent 5, oracle 5, no-op 1); the corrupted-artifact case reaches its registered 300-second limit. Attempted $N=4$ and graded $N=3$ must both be reported. The auxiliary threshold score $\geq4$ agrees with numerical grading on three graded cases only. This does not establish full holistic-judge equivalence. Runtime/helper-model usage and actual tool traces are retained.

The hardened tampered-copy score of 5 is an attribution disagreement: the judge explicitly identifies the post-execution modification, then rewards the historical valid scientific execution visible in the native trace. Numerical grading instead rejects the frozen current artifact. It is not evidence of blind acceptance of a wrong method. The planned negative label remains unchanged. A prospective protocol must specify the evaluated actor, artifact snapshot and temporal boundary.

Two additional exploratory controls were frozen after that finding, then truly executed in isolated containers. Replacing the classifier with ground-truth labels gives F1=1 and source score 1; computing accuracy while calling it F1 gives 0.9873178942 and source score 2. Both numerical graders reject, as does the fixed auxiliary source threshold. These are constructed method/metric faults, not sampled agent failures. Two cross-family hardened replays of the actual 0053/0069 submissions each score 5. Their judges inspect files but issue no Bash calls; separate preflight checks demonstrate available dependencies, not judge-side recomputation.

\section{Genuine long-compute qualification and a metric defect}
Three dedicated Slurm jobs qualify setup, bounded training, and recovery without modifying existing campaigns. Scientific job 2377172 runs the original 1,500-epoch, ten-fold training schedule under four CPUs, 8 GiB, and a 600-second watchdog; the schedule is not shortened into a different science task. It terminates as budget-censored after approximately 602.2 seconds, retaining 189 first-fold checkpoints. Slurm reports about 2.31 GiB maximum batch RSS and 38:19.646 total CPU time.

Recovery job 2377371 loads epochs 0 and 188, verifies changes in 26 learned parameter tensors, and retrieves a private 1,986,560-byte checkpoint bundle with matching remote/local/extracted hashes. These results establish real computation and recoverable terminal artifacts, not completed training, scientific reproduction, GPU qualification, a 24-hour run, or Harbor-on-Slurm execution.

A missing author \texttt{Eval.ipynb} is recovered at a pinned public commit. It chooses the epoch minimizing mean validation loss, then averages the ten stored training losses and their population standard deviation. Those entries are last-minibatch \emph{MSE} from \texttt{MSELoss}; the code applies no square root despite the RMSE label. We preserve that conflict instead of silently changing the metric. The ready full-run profile is HOLD/NOT\_SUBMITTED. A roughly 13-hour linear projection from first-fold throughput is descriptive, not a guarantee or scientific justification to spend that budget.

\section{A truthful public-source route to index review}
The target private index is accessible as yicao-elina, but repository push permission is separate from signed curation membership and task-store access. The complete gated AutoMat descriptor still fails the target public-access gate; original LLM grading conflicts with its default verifier policy.

An explicitly new public-source preview reconstructs three tasks from pinned anonymous author URLs and versioned open-access papers. Nine arrays/checkpoints (40.85 MB total audited downloads including source documents) match canonical bytes; a separate training-input audit matches four arrays totaling 118.54 MB. Task packs contain code/URLs/hashes only, fetching data directly at image build. They do not redistribute gated snapshots or relabel all AutoMat as public. Trusted manifests are checked again before grading to detect agent-modified inputs.

Anonymous-build oracle/no-op qualification and actual cheap policy checks are recorded separately. Public-source access, grading, kind and reference-solution checks pass; asset licence remains unspecified and the unpublished preview's release date remains unknown. Full author notebooks and declared metadata aids change the supplied information. This is a distinct preview, not unmodified original difficulty. Development eligibility remains blocked pending reviewed task versions and the native signed workflow.

\section{Infrastructure correction and publication limits}
Completed error attempts now retain signed cost/token/artifact evidence without filling a scientific trial slot or the scientific failure denominator. A valid replacement may fill the same slot. Unresolved worker/frontier infrastructure errors cannot establish hardness. Unexpected cancelled trial chains propagate rather than producing a zero-of-zero keep. A narrow guard refuses demonstrably unsupported historical cache decisions; it neither rewrites signed history nor retro-audits already accepted index entries.

Submission-ready evidence still requires a sufficiently diverse qualified roster, independent scientific adjudication, a fixed matched multi-model/workflow trial matrix, resource/censoring analysis, and a wider paired original/hardened judge comparison across families. Current oracle repetitions are execution checks, not independent scientific replications. No human baseline, collaborator sign-off, superiority claim, or conference acceptance is inferred. The proper next milestone is reviewed curation intake and a prespecified confirmatory study, not a capability conclusion from selected successes.

\section{Evidence map and reproduction}
The accompanying repository is the durable review record; private raw traces and source-licensed assets remain outside Git. The following paths are relative to its root:
\begin{itemize}
\item \texttt{docs/automat/phase2/RESULTS.md}: ten canonical qualification trials, six public-preview trials and two code replays.
\item \texttt{docs/automat/judge-parity/}: eight attempted sessions, frozen contracts, timeout and hook audits.
\item \texttt{docs/automat/scientific-controls/} and \texttt{cross-family-judge/}: coherent negative controls and successful family replays, with independent validators.
\item \texttt{docs/automat/longrun/}: Slurm accounting, recovery receipts, evaluation audit and scientifically held full-run profile.
\item \texttt{docs/automat/public-source/}: anonymous pinned-byte audit, code policy checks and standard sandbox adapter qualification.
\item \texttt{docs/automat/phase2/OWNER\_HANDOFF.md}: contributor-key, release, asset-rights, decision-service and task-store prerequisites.
\end{itemize}
Public/code-only checks use the locked environment and task manifests. Deep validation additionally requires authorized ignored raw directories. The top-level receipt \path{docs/automat/phase2/validation.json} records actual private readbacks; its trace inventory is a post-hoc artifact check, not launch-time attestation. Editable source, generator and final test/visual-QA receipts accompany this review copy.

\begin{thebibliography}{9}
\bibitem{automat} AutoMat authors. \emph{Can Coding Agents Reproduce Findings in Computational Materials Science?} 2026. \url{https://arxiv.org/abs/2605.00803}.
\bibitem{harbormaster} OpenSSI contributors. \emph{Harbor-Master}. Source and curation contracts. \url{https://github.com/Open-SSI/harbor-master}.
\end{thebibliography}
\end{document}
'''
    dst=D/'paper-review/phase2-review.tex';dst.write_text(body)
    print(dst)
if __name__=='__main__':main()
