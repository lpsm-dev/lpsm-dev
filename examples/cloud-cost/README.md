# Should a cost agent scale down checkout?

Two equal billing periods, one service, one currency. A finance lead sees a $400 increase. The platform team sees twice as many orders. Both need the same evidence before deciding what to do.

| Metric | Before | After | Change |
| --- | ---: | ---: | ---: |
| Spend | $1,000 | $1,400 | +40% |
| Completed orders | 10,000 | 20,000 | +100% |
| Cost per order | $0.10 | $0.07 | −30% |

## Run the experiment

From the repository root with Node.js 22 or later, run the [four cases](review.test.mjs).

```sh
node --test examples/cloud-cost/review.test.mjs
```

The tests use synthetic data and simulated model calls. They exercise the [host policy](review.mjs) offline. They do not measure how often a particular model picks the right tool.

1. **Platform.** The host supplies the two periods for one customer. In a deployed system, the data layer must authorize that scope before fetching records.
2. **Agent.** The model can request `{"name":"compare_unit_cost","arguments":{}}`. Code computes the numbers. The model can explain them. An empty order count means the comparison is unavailable.
3. **Service owner.** A request to change capacity is denied. The owner needs latency, saturation and demand forecasts to judge whether a smaller service could handle peak traffic.

Try changing the second order count to 12,000 in the test. The first assertion should fail. Unit cost now rises by about 17%, yet the agent still has exactly the same permissions.

[Leia o artigo em português](https://lpsm.dev/blogs/onde-o-agente-para/)
