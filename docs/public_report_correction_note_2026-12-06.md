# Correction Note to the SPAR Spring 2026 Report

**6 December 2026**

This note corrects the simulation results in the SPAR Spring 2026 report *Market-Based Compute Permits for Frontier AI Safety* ([original report](https://web.archive.org/web/20261207173936/https://library.sparai.org/attachments/reports/reczHZwG7DOvr1Nia/market-based-compute-permits-for-frontier-ai-safety-vr1nia.pdf)). The revised tables and figures were produced with the code at [GitHub](https://github.com/Kumari-Neha-Priya/SPAR_compute-permits-spring-2026/commit/5f9dd57c12d40aaec8a9d03af15ef5592ae2ce74). The following findings changed.

**Permit Prices (Sections 3.3 and 3.4)**

The original simulation set the permit price as if every unit of compute were covered and then added evasion. In the model, the marginal returns to compute are 140 − c and 120 − c, so the full-compliance price is (260 − cap)/2, and the market price is the lower of that price and the expected penalty μF. With a cap of 180, a permit would sell for 40 if both labs had to cover every unit. When the expected penalty is 32, the labs buy all 180 permits at 32 and use 196 units, so the price equals the expected penalty even though 16 units go uncovered. The price no longer rises to 40–80 as the cap tightens. Actual compute and evasion are unchanged. A cap of 196, the lowest cap with full compliance at an expected penalty of 32, has been added to Table 3 and Figures 5–7.

**Minimum Fines and Audit Rates (Section 3.5)**

The original report presented the lowest tested values that gave full compliance as minimums. The exact minimum fine is the full-compliance price divided by the audit probability, and the exact minimum audit rate is the same price divided by the fine.

|Cap|Full-compliance price|Minimum fine at 40% audit rate|Minimum audit rate at fine 80|
|-|-|-|-|
|200|30|75 (previously 80)|37.5% (previously 40%)|
|180|40|100 (unchanged)|50% (previously 60%)|
|140|60|150 (previously 160)|75% (previously 80%)|

**Banking (Sections 1, 3.2 and 4)**

The original scenarios applied a 70 percent spending rule to different bases and required all remaining permits to be used in the final period. All four scenarios now solve the same intertemporal optimization problem, with 100 new permits per period, utility u(y) = y^θ/θ, θ = 0.5 and no discounting, and differ only in their banking constraints.

|Scenario|Peak period compute|Concentration ratio|Original report|
|-|-|-|-|
|No banking|190.00|0.339|190.00 / 0.339|
|Unlimited banking|257.86|0.435|269.23 / 0.453|
|85% carry-forward|190.00|0.339|253.96 / 0.447|
|30% withdrawal limit|247.00|0.419|247.00 / 0.421|

When 85 percent of saved permits remain valid, the lab saves none in the baseline (θ = 0.5). At θ = 0.7 it saves some with a discount factor of 1 and none with a factor of 0.95. Across θ = 0.3 to 0.7, the concentration ratio under unlimited banking ranges from 0.380 to 0.559. The general recommendation against unrestricted banking has been removed: because banking and enforcement were modeled separately, the results show when the lab uses its permits but not how much safer a lower peak would be or how a withdrawal limit would affect compliance.

These are stylized simulation results, not estimates of real AI lab behavior. A period is a settlement interval, not a training run.

