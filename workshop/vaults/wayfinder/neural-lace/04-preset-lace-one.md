type: experiment
status: open
blocked-by: 1,2,3

## Question

Does preset lace-one beat its base on cost per RIGHT answer?

Answered by bench rows: `benchGHM.py --exam ... --arm bare --arm x-apex --arm lace-one`, at least 3 runs an arm,
ranked by `armsGHM.py`; lace-one wins only if every run is RIGHT. Made 2026-12-04 by makeGHM.py.

## Spec

`python -B workshop/build/makeGHM.py preset lace-one "<for>" --from x-apex`, add `index.synapse`, `route.nerve` and
`route.focus`. NOT `route.reflex` beside `route.nerve`: the nerve piece carries the reflex hook behind its native
first layer and its installer refuses where the reflex's own hook is wired (ticket 07); `makeGHM.py check-preset lace-one`; `lookGHM.py diff x-apex lace-one`. Free checks first: each piece's
selftest, `synapse.py replay`, the live reflex run of ticket 02. The paid bench is Max's gate (`bench_go`).
