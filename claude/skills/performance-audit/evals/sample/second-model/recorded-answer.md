Speed

1. Delete the VM after the step returns, not before. Evidence: vm.delete. Saving: about 11 s per step run. Effort: S.
2. Bake dependencies into the VM image. Evidence: deps.install. Saving: about 30 s per step run. Effort: M.
3. Add an index on job_events. Evidence: general practice. Saving: large. Effort: S.

Token spend

1. The plan step has duplicate retries. Add an idempotency guard to runStep. Evidence: jobs with two plan runs. Saving: every second plan run. Effort: S.
2. Run plan on the small model. Evidence: cost by step. Saving: most of the plan cost. Effort: S.
