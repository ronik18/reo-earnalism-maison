# Selfish Giant: staged motion proof and resource estimate

Proposal only, based on the existing rates, ledger and source inputs pinned in the companion JSON. No job, reservation, contract allocation, freeze, pick or provider request was made.

The edition currently counts **37.569728 CU against its 60 CU lifetime cap**, across both ruled roots and all months. This includes the historical edit-test4 reservation; it is neither treated as running nor released. Headroom under that cap is **22.430272 CU**, not a fresh account balance.

## First proof: the lift and blossoming tree

Target **f01s010-4**. The mapped historical substitute shows fleeing children instead of the Giant gently lifting the one boy into the tree. A camera pan cannot supply that action. Propose one controlled still batch, then a native-motion shot proof only if a still qualifies. This is not the whole 81-second scene.

| Stage | Bound and existing rate basis | Conservative forecast |
|---|---|---|
| Still composition | One shot, three Qwen-Image-Edit candidates, bf16 on Colab G4 RTX PRO 6000 (>=70GiB), 12.4 CU/h; 40 steps; 10 s/step, 1,500 s setup, 120 s export and 15% margin | 3,243 s; 11.170333 CU |
| Native motion | Two chained 121-frame HD Wan clips, one take each; measured 215 s/clip A100 or 900 s/clip L4, 15% margin plus 900 s setup and 120 s export | Worst fallback 3,090 s; 2.746667 CU |
| Combined | Existing budget.forecast / forecast_seconds; larger reservation of preferred and fallback, rounded up | 6,333 s; 13.917 CU |

Propose a **14 CU ceiling and 1.8 active-compute hours**, zero retries. Counted plus the proposed ceiling is 51.569728 CU, below 60. Allocation, network, reference/rights waits and independent review are outside this active-compute estimate; no readiness date is promised. The existing measured 1280x704 route is not certified at final 1920x1080 delivery. Scaling a clip does not establish quality.

Before execution, the principal must independently review the estimate and exact source-bound composition, secure qualifying boy/Giant/location references, and freeze a bounded proof contract. Existing references/proofs that remain conditional do not qualify. The full-film draft remains unfrozen, with its zero allocations unchanged. No motion stage starts without actual still acceptance. After one motion run, the entire clip needs independent temporal review at native and final size; a high defect remains HOLD, without an automatic retry.

Any later dispatch goes through the principal's canonical reservation authority and existing Colab-first workflow. Runpod fallback has **no quoted dollar allocation in this proposal**: current hardware/storage price and funded readiness must first be read, and an exact worst-case USD reservation must fit the unchanged $15 managed-GPU/$75 aggregate limits. No new provider or resource is requested. Gemini QA only through `eav gemini-review` and the shared budget under current authority; no paid call is made or newly authorised by this remediation.

## Why the full film cannot be frozen from this estimate

A sensitivity case of one three-candidate G4/bf16 batch for each of **46 restricted planning slots** (22 historical holds plus23additional HOLD verdicts and1pose-only reference), and one two-clip motion batch per 15 scenes, projects **555.035323 new CU**. The other 14 inspected inputs remain conditional still reuse pending reciprocal review; two original hashes are still missing. This is an illustrative assumption, not a reviewed motion plan or full-film upper bound. It exceeds remaining title headroom. Repeating every HOLD is neither authorised nor proposed.

**LC-03 remains open for the full-film contract.** The immediate work is to prove the hardest controlled action, reuse independently qualifying originals, and build a source-complete, measured shot/motion plan. The principal reviews that plan against the same ledger before integration freeze. No cap increase, lower quality threshold or omission of story beats is proposed.


## PR142 record correction, 18 December

The historical 17 December matrix and its 22 hold flags remain unchanged. `remediation-matrix-20261218.csv` adds review state/action/evidence columns: 24 restricted planning inputs (23 explicit HOLD verdicts plus f01s009-1 CONDITIONAL_POSE_REFERENCE_ONLY), 14 conditional still inputs and two missing originals. The original verdict strings are retained; pose-only is held for production planning rather than silently accepted. No pick, hold file, approval or asset changed. The current proposal binds that new matrix and the revised draft; historical review pins still identify their original snapshots.

The G4 CU rate is measured in prior title settlements; the 3,243-second edit duration remains a conservative planning assumption, **not a measured G4 benchmark**. Its recalculated 11.170333 CU plus motion 2.746667 CU is 13.917 CU, so the superseded 6 CU proposal becomes a **proposed 14 CU ceiling**, not an allocation or permission. Verify exact job timing, current ledger and qualifying references before any reservation. After six failed Colab allocation attempts, HOLD unless a current RunPod quote and reserved worst case fit the remaining managed-GPU envelope. No paid fallback is dispatched.


Revision provenance (LR2-01): this current proposal supersedes JSON SHA256 `900fc041705386acc7f62ff3965062cfdb30f571c088142c1e6e4ea7bd1b69f9` at commit `a0ae406b471cc9a36df05ecc3b65de90b45b7c41`. The older bytes remain in Git; the same dated filename was retained. Principal review: [PR142 record corrections](https://github.com/ronik18/reo-earnalism-maison/pull/142#issuecomment-7830342676). This records history only; no ceiling is approved or reserved.
