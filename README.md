# ltpz-real-yield

Data and code behind my Seeking Alpha piece on PIMCO's 15+ Year U.S. TIPS ETF (LTPZ), December 2026. Rating: HOLD, adding around $43.65. The main finding: the real rate for 2036-46, the part of the curve LTPZ really owns, is above every month from 2003 to 2025 on both of my fitted curves and on the Fed Board's (3.64% on mine on 4 Dec, 3.61% on the Board's on 27 Nov), and a plain two-bond check gives 3.69%. When it was this high before, long TIPS beat cash over three and five years every time, but the Fed was always cutting or on hold, never hiking. Today it's hiking. I tried other angles along the way too (the gap to the Cleveland Fed model, a liquidity noise index, switch rules). Those scripts are still here, including the ones that didn't work out.

Everything here is public data. Run the scripts and you should get the same numbers I used.

## How to run it

Python 3 with pandas, numpy and statsmodels. From anywhere:

```
python scripts/get_big_files.py   (run this first: three Fed files are too big to upload here, this downloads them)
python scripts/ltpz_holdings.py
python scripts/real_yield_history.py
python scripts/breakeven_vs_forecasters.py
python scripts/oil_and_breakevens.py
python scripts/carry_and_scenarios.py
python scripts/tips_vs_cleveland_model.py
python scripts/who_holds_and_who_pays.py
python scripts/treasury_buybacks.py
python scripts/cpi_plumbing.py
python scripts/debt_management.py
python scripts/etf_mechanics.py
python scripts/ytd_attribution.py
python scripts/switch_trade.py
python scripts/second_check.py
python scripts/gap_history.py
python scripts/dealer_hedge_test.py
python scripts/switch_backtest.py
python scripts/long_end_and_curve.py
python scripts/scenarios_and_rules.py
python scripts/tips_curve_rv.py
python scripts/who_was_right.py
python scripts/fit_variants.py base     # about 5 minutes each: fits the real curve at every month-end
python scripts/fit_variants.py nogap
python scripts/forward_robustness.py
python scripts/fedboard_check.py
python scripts/fund_facts.py
python scripts/ltpz_yield.py
python scripts/supply_series.py
python scripts/tax_facts.py
python scripts/tips_forward_ladder.py   # about 5 minutes
python scripts/fed_float.py
python scripts/seasonal_5y.py
python scripts/i_bond_and_schedule.py
python scripts/risk_and_fed.py
python scripts/real_yield_fair_value.py
python scripts/supply.py
python scripts/forecasters_history.py
python scripts/inflation_pace_and_fed.py
python scripts/surveys_vs_model.py
python scripts/inflation_accrual.py
python scripts/episode_table.py
python scripts/breakeven_trade.py
python scripts/ltpz_fund_details.py
python scripts/tips_turnover.py
python scripts/noise_checks.py
python scripts/tips_noise.py
python scripts/freeze_rule.py
python scripts/test_rule.py
python scripts/gap_decomposition.py
python scripts/auction_cycle.py
python scripts/buyback_signal.py
python scripts/us_vs_uk.py
python scripts/entry_timing.py
python scripts/two_source_checks.py
python scripts/chart_data.py
python scripts/chart_data_extra.py
python scripts/check_numbers.py
```

Run them in that order, the later scripts read earlier output from results/.

## Which script gives which number

tips_noise.py is the liquidity gauge. For every month-end since 2003 it fits a Nelson-Siegel real curve through all TIPS with 3 to 30 years left, using the Treasury's FedInvest end-of-day prices (data/other/fedinvest_tips_prices_history.csv, parsed from the FedInvest historical price pages; coupons and maturities from Treasury auction data). The root-mean-square miss is the noise. It's 4.3 bp now against a 45.2 bp peak in November 2008. It also tracks how rich or cheap the newest 10-year TIPS is, fits the Cleveland gap on noise (a weak fit, R2 0.14, so I don't quote a point estimate from it), and splits the realised-inflation test into calm and stressed months.

A correction to my own first version of the fair value. I measured the "normal premium" against the ACM path only, then added it to all four anchors. That mixes measures. Only the ACM end (2.59) was consistent. The script now prints that mixed version marked as superseded. Below it is a consistent 30-year version: years 1-10 from the ACM path, years 11-30 from a long-run anchor (HLW or the Fed's dot), with the premium measured against that same path. That gives fair values of 1.69 (HLW) and 1.59 (dot). The script also splits the 10-year real premium excess into the part shared with nominal Treasuries (ACM term premium) and the part specific to TIPS, and compares LTPZ with a 5-year TIPS held to maturity.

fund_facts.py lists the comparison funds as their issuers publish them: TIP and STIP from iShares, SCHP from Schwab, read 7-8 Dec 2026, with each figure's as-of date. It also sums LTPZ's distributions over the last 12 months and shows the months with no payout. I didn't use the funds' 30-day SEC yields (around 9-10%), which look inconsistent with their own real yields and yields to maturity. ltpz_yield.py now also prints the LTPZ price that would put its holdings at a 3.5% real yield (the "add near" level in the piece), and the short end of my curve.

fedboard_check.py is the independent check. It uses the Federal Reserve Board's own TIPS and nominal zero-coupon curves (Gurkaynak, Sack and Wright; feds200805.csv and feds200628.csv, from federalreserve.gov/data/yield-curve-tables). It computes the 2036-46 real forward (3.61 on 27 Nov 2026, a correlation of 0.999 with my fit since 2003). Because both of the Board's curves are built the same way, it also splits the rise since December 2024 into the nominal forward (+0.65) and the forward breakeven (-0.28). That replaces my earlier FRED par-yield approximation, which put the nominal move at +0.99 and was wrong.

ltpz_yield.py prices LTPZ's 30 September 2026 N-PORT holdings at the latest FedInvest prices: a real yield of 3.29% and a duration of 17.9.

forward_robustness.py now also splits the top-tenth months by Fed direction (the six-month change in the target rate). None of the 17 top-tenth months before 2026 came with the Fed hiking.

forward_robustness.py tests the headline number, the 2036-2046 real forward, three ways:

- the curve through every TIPS (curve_params_base.csv from fit_variants.py base);
- the same curve with every bond that has 9.5 to 14.5 years left removed (fit_variants.py nogap);
- no curve at all: the TIPS nearest 10 years and nearest 20 years to maturity, with the forward taken between their Macaulay durations.

The three agree to within 0.05 today. The two-bond version was higher only in October and November 2008 and April 2009.

The script also does three more checks:

- It compares the forward with the HLW neutral rate (a median gap of 0.65 since 2003).
- It runs the signal test: after months in the top tenth of the forward, what the 20-year real yield did and what a 20-year real zero-coupon TIPS earned over cash (3-month bill less CPI) at 1, 3 and 5 years. The look-ahead in the top-tenth cutoff and the two-episode sample are the things to be careful with.
- It explains the 2025-26 rise. ACM's expected path and term premium, fitted on monthly changes 2003-2024, account for about 0.13 of the +0.88. An earlier version used FRED par yields for the nominal side (+0.99). That's superseded by fedboard_check.py (+0.65), which shows about a third of the real rise was TIPS-specific.

curve_lib.py holds the curve-fitting code shared by these scripts.

supply_series.py tracks long Treasuries (15+ years left) quarterly since QT began, for TIPS and nominals separately. Fed holdings come from NY Fed SOMA quarter-end files in data/other/soma_q. Amounts outstanding are par divided by percentOutstanding where the Fed holds a CUSIP, and auction totals where it doesn't. It finds the nominal private float grew faster than TIPS (+58% against +38%), and the Fed's coupon holdings have been flat since end-2025.

tax_facts.py checks that the two IRS Publication 550 (2025) passages are in the saved excerpt: I Bond interest can be postponed until cashed, and TIPS inflation accrual is reported as OID each year.

The lead chart is Datawrapper fDOud, built from results/chart_forward_2036_46.csv.

tips_forward_ladder.py builds the forward and ladder series used in v17. At every month-end since 2003, it fits a real discount curve directly to the clean price of every TIPS with 1.5 years or more left, using Treasury's FedInvest prices. It uses Nelson-Siegel, or Svensson once there are 15 bonds or more, with errors weighted by 1/duration. Typical fit error is about 5 bp of yield. From each curve it takes:

- the real forward for 2036-2046 (10 to 20 years) and 2046-2056 (20 to 30 years);
- the payout of a TIPS ladder: real income per $100 a year from a ladder maturing every year for 20 or 30 years.

The 30-year numbers need a bond with at least 28.5 years left, so they cover only a few months in 2003 and then 2010 onward. Careful: FRED's 20-year real constant-maturity yield sits about 15 bp below the actual 19-21 year TIPS, so forwards built from FRED's 20-year and 30-year points come out too high. Use the fitted curve.

fed_float.py measures the Fed's share of TIPS with 15+ years left (LTPZ's universe) when QT started (June 2022) and now. It uses NY Fed SOMA holdings, and amounts outstanding from auction totals (face) and MSPD table 3. It also computes the growth in the privately held float, and the Fed's take of the last three February 30-year auctions.

seasonal_5y.py checks whether CPI seasonality flatters the 5-year TIPS yield (it adds about 3 bp a year, so no).

i_bond_and_schedule.py prints three sets of facts:

- the I Bond terms for November 2026 to April 2027, as reported by Tipswatch and Wolf Street on 30 Oct 2026 (TreasuryDirect refuses automated reading);
- the TIPS dates from Treasury's tentative auction schedule (data/other/treasury_tentative_auction_schedule.txt);
- the ladder gap years.

risk_and_fed.py covers the risk side of a five-year Buy:

- how often real yields rose more than the zero-real-return line over five years;
- LTPZ's and TLT's worst peak-to-trough falls;
- the 13-month base rate for real yields being lower;
- what the 30-year real yield did after the first hikes of 2015 and 2022, and since September 2026.

The tax point in the piece is from 26 CFR 1.1275-7: the inflation adjustment is taken into income each year. I couldn't find a reliable published figure for retail trading costs in individual TIPS, so the piece says so.

real_yield_fair_value.py asks whether a 3.30% 30-year real yield is good value. It takes four estimates of the expected real short rate in CPI terms:

- the Fed's longer-run dot: 0.94;
- the NY Fed's Holston-Laubach-Williams r*: 0.75;
- the forecasters' 10-year bill less their 10-year CPI: 0.70;
- the ACM model's expected short-rate path less forecasters' CPI: 1.84.

To those it adds the median gap between the 30-year TIPS yield and the market's expected real short rate since 2010, which is 0.75. That gives a fair range of 1.45 to 2.59.

The script also does four more things:

- It checks the 10-year against pre-QE years (2003-07).
- It prints what happened to the real yield after past high readings.
- It compares 10, 20 and 30 years per unit of duration.
- It runs five years in LTPZ as a duration-matched par bond rolled each year.

Careful: the 2010-onward norm includes QE, and the 30-year is compared with a 10-year expected rate.

One correction while I was in here. Earlier drafts called FRED's THREEFYTP10 the "ACM" term premium. It isn't. It's the Kim-Wright model from the Fed Board. The real ACM figures come from the NY Fed's ACM file in data/other.

supply.py prints the fiscal 2026 and 2025 deficits from the Monthly Treasury Statement, as a share of GDP. The Treasury debt mix (bills and TIPS shares) comes from debt_management.py.

The auction rules quoted in the piece come from 31 CFR Part 356, as published on eCFR on 6 Nov 2026 (data/other/cfr_title31_part356_2026-11-06.txt): the $10 million noncompetitive limit, noncompetitive bids getting the high yield, and the par floor at maturity.

forecasters_history.py reruns the who-was-right test with the Philadelphia Fed's professional forecasters in place of the Cleveland model. When the forecasters' 10-year CPI sat 0.3 or more above the breakeven, the CPI that followed beat the breakeven 86% of the time (7 quarterly starts, all from 2003 and 2008-09). Below 0.2 it was 10%. A straight line through the same points puts today's 0.29 spread on the losing side, at about -0.26 a year. It's the same two episodes as the model test, so I treat it as two observations, not 28.

inflation_pace_and_fed.py has three parts:

- It shows how fast CPI is running: headline 5.7% annualised over three months, core 3.7%.
- It checks how much of the autumn fall in breakevens oil explains (about two-thirds, from a 2010-2025 monthly fit).
- It shows what the 10-year breakeven did in the year after each cycle's first Fed hike since 2003.

surveys_vs_model.py asks whether the Cleveland model is just overreacting to recent CPI. It puts the Philadelphia Fed's professional forecasters (10-year CPI, 2.49 in the November survey) and Michigan's 5-10 year consumer expectation (3.3) next to the model and the breakeven. The model sits 0.18 above the forecasters, when it has usually sat 0.34 below, so it's the outlier. The breakeven is 0.29 under the forecasters against a usual 0.14.

inflation_accrual.py works out how much inflation LTPZ's bonds accrue over the next few months. TIPS follow CPI with a lag, so October's print already fixes the accrual to 1 January (0.13%). For November and December it adds the usual seasonal gap between unadjusted and adjusted CPI (about -0.3 points each since 2015) to a trend. Careful: October 2025 CPI was never published, so the script only uses true one-month changes.

episode_table.py builds the table of the four wide-gap episodes (2003, 2008, 2016, 2018) and today. Each row shows the forecaster spread at the time, then what a 10-year TIPS bought at par earned over a 10-year nominal bought at par in the next 12 months. The prices come from FRED's 10-year real and nominal yields, plus the TIPS inflation accrual with its three-month CPI lag. I price the bond a year later off the 10-year yield even though it has 9 years left, which is a small roll error. It also prints curve noise, dealer turnover, and the model and breakeven moves.

breakeven_trade.py sets entry, target and stop for long 30-year TIPS against 30-year nominals and checks how often, since 2011, the target came before the stop from a similar starting point. The weeks overlap, so treat the hit rate loosely.

ltpz_fund_details.py prints LTPZ's fee from its summary prospectus and its average daily trading from Nasdaq's daily history.

tips_turnover.py is the level check on liquidity. It takes primary dealers' TIPS volume from the NY Fed (PDTIPSTOT) and divides by TIPS outstanding from the Monthly Statement of the Public Debt, then does the same for nominal coupons, and compares the two. That ratio is 0.35 now, its median since 2013. It also compares dealer volume in TIPS over 11 years with nominal coupons over 11 years. That one is 1.90% now against a 3.13% median, the 14th percentile, which is why I don't rule out liquidity at the long end. Careful: the NY Fed series called PDTRGST-TOT is not TIPS, use PDTIPSTOT.

noise_checks.py tests the noise gauge. It reruns it daily through March 2020 (4.5 bp on 9 March, 9.4 on 19 March), checks it against the number of bonds (correlation +0.11), refits on a fixed 5 to 25 year band (0.92 correlation with the full version, at its median now), and runs the same measure on nominal notes and bonds at quarter-ends (6.1 bp now, the 88th percentile).

who_was_right.py compares the Cleveland model's expected inflation and the FRED breakeven (T10YIE, T5YIE) at each month since 2003 with the CPI-U that came over the next 10 and 5 years. It only counts windows that ended before 2020, so the 2021-22 surge can't do the work. CPI beat the 10-year breakeven in 27% of all months but 88% of months when the model was 0.3+ above it. A regression with no threshold implies about +0.19 a year today at 10 years. The windows overlap so much that they hold about 1.7 windows of independent data, and the wide months come from two episodes, so the script prints no standard error. Later windows all run into 2021-22 and the fit fails on them.

freeze_rule.py sets the trading rule from 2003-2014 data only, without looking at returns, and writes it to results/frozen_rule.json: enter at a gap of 0.70 (the 90th percentile), stop at a 63 bp fall in the 20-year breakeven, hold 12 months. test_rule.py reads that file and runs it once on 2015-2026. Four closed episodes average -3.5 points; out of sample +0.7 and -3.9. With episode results swinging by 4.8 points, telling a true +3 from zero would take about 20 episodes, so this can't settle the timing question either way.

gap_decomposition.py splits each move in the Cleveland gap into the model side and the TIPS side. Over the past year the gap widened 0.46, and TIPS breakevens supplied 0.07 of it. Across five past entries breakevens supplied 29% of the closing.

Earlier scripts (switch_backtest.py, target/stop tables in scenarios_and_rules.py) explored thresholds and stops after seeing results. They're kept for transparency, but the frozen rule is the test I stand behind.

tips_curve_rv.py fits a real yield curve through every TIPS from the Treasury's own end-of-day prices, every month-end since December 2023. The Fed-heavy 2046 and 2048 bonds yield the same as their neighbours (Fed ownership: -0.24 bp per 10 points, t -0.9). Every LTPZ bond sits within 2.1 bp of the curve. It also shows how a plain Nelson-Siegel fit invents a 6 to 8 bp wave at the long end.

auction_cycle.py is the event study around 41 long TIPS auctions since 2010. No cheapening before, a +3.2 bp bounce in the 30-year breakeven in the 10 days after, and that bounce has gone in the last six auctions.

buyback_signal.py tests buyback offers as a dealer-pressure gauge. TIPS offers predict nothing. Long nominal offers do (+0.45 bp per 1x of offers against the cap, t 2.4), and they've dropped to $4.5bn an operation.

us_vs_uk.py compares US breakevens with the Bank of England's inflation curve. The year's cheapening is mostly American, and the autumn leg was global.

entry_timing.py checks whether starting the switch in December or March matters. It doesn't.

switch_backtest.py answers "has this ever worked". It runs the switch on LTPZ's and TLT's monthly total returns since October 2009, acting only after each month's Cleveland gap would have been published. Any month: -0.2 over 12 months on average, positive 53%. Gap 0.6 or wider: +1.8, 11 of 16 positive. It also rebuilds the switch from 20-year yields back to 2004 (0.92 correlation with the funds), where gap 0.7 or wider averaged +11.1, or +4.1 without the 2008-09 unwind. Then the breakeven's volatility (3-month sd 20.2 bp) and how often a +25 bp target beat a -40 bp stop.

long_end_and_curve.py has the fair value at 10, 20 and 30 years (expected inflation minus breakeven; 30-year 0.49, 98th percentile since 2010), the 20-year kink (entry about 2.14% without it), why the long end beats 10-year TIPS per dollar, the switch's curve exposure and a TLT/TLH hedge, and the out-of-sample test of the gap regression (slope -0.67 before and after 2015).

scenarios_and_rules.py has the three paths and their P&L (my probabilities), the target/stop arithmetic and position size, the carry and roll of the switch, and the check of market returns against N-PORT NAV returns.

ytd_attribution.py is the opening. It takes LTPZ's and TLT's bonds at the start of the year from N-PORT, moves each bond's yield by the change in the Treasury curve at its maturity, and reprices it on 3 December. LTPZ -7.59% against TLT -4.38%: rising nominal yields cost 11.75 and 9.26, falling breakevens another 1.62 for LTPZ, inflation accrual added 3.56. Of the 3.21-point gap, 2.49 is LTPZ's longer duration (18.1 against 16.0 at the start of the year). The model lands within 0.1 of LTPZ's actual return and 0.6 of TLT's.

switch_trade.py sizes the switch. Real yields have moved 0.79 bp per 1 bp of nominal over the past two years, so $82 of LTPZ matches TLT's duration and about $104 matches its expected rate exposure. It prints the entry (2.21% breakeven at LTPZ's maturities), the target and stop, the carry with CPI's seasonal pattern (negative for the first three months) and the roll-down.

second_check.py compares the breakeven with the Philadelphia Fed forecasters instead of the Cleveland model. The gap is 0.29, 67th percentile, so TIPS look cheap against swaps far more than against forecasts.

gap_history.py is every episode since 2003 where the Cleveland gap went above 0.7, what happened 12 months later, which side did the closing, the regression of the 12-month change on the level (slope -0.67, t -5.5) and the calendar pattern.

dealer_hedge_test.py checks whether dealers' record TIPS position looks hedged against nominal Treasuries. It doesn't in the cash data. Swaps and futures aren't in the NY Fed data, so that's as far as it goes.

ltpz_holdings.py prices every TIPS LTPZ held on 30 September 2026 off the fund's own marks in N-PORT. Real yield 3.32%, duration 18.1 years, average price 67.2, the Fed's 29% share of the bonds (53.1% of the 2046, 52.8% of the 2048), and the share sales and redemptions by quarter ($409.2m in, $7.3m out in Q3).

real_yield_history.py has the 20-year at 3.17% and the five other days at or above it (all 2008), the 10-year at 2.95%, the 30-year at 3.30%, the breakevens, the auction count (6 of 59 long TIPS auctions cleared above 3.30%, last in October 2001), the gap to the Fed's real neutral rate (2.10 points, previous high 1.89) and CBO potential growth (1.93% a year).

breakeven_vs_forecasters.py (an earlier, looser version of forecasters_history.py, which only uses windows ending before 2020) scores the 10-year breakeven and the Philadelphia Fed SPF median against the CPI that came over the next ten years, 2003 to 2016. 49% overall, and the 17 quarters with a gap of 0.3 or more (CPI beat the breakeven by 0.85 a year).

oil_and_breakevens.py is the split of the move since 30 September into the part Brent explains and the rest.

carry_and_scenarios.py has the reference CPI figures (1.08% of principal growth locked in for 1 October to 1 January), the 12-month grid (5.7% base case against the 4.71% one-year Treasury) and the comparison with a same-duration nominal Treasury.

tips_vs_cleveland_model.py is the main finding. The Cleveland Fed's inflation model doesn't use TIPS, so I compare TIPS against it. In November nominals and swaps priced 3.13 points of inflation compensation against a 2.20% breakeven, a 0.93 gap, the widest since January 2009. It also prints the 2008-09 path of the gap.

who_holds_and_who_pays.py has the NY Fed dealer positions (record $41.1bn on 4 November, 1.85% of TIPS outstanding), who was allotted each 30-year TIPS auction (pensions and insurers 0.0% in August), and what the cheapness costs the Treasury a year ($8.2bn on the SPF forecast, $12.0bn on the Cleveland model).

treasury_buybacks.py reads every Treasury buyback operation and the schedule published at the November refunding. Long nominal operations went from $2bn to $6bn each on 24 September; this quarter has $48bn of room for long nominals against $0.5bn for long TIPS (1.0%), while TIPS are 7.5% of debt maturing after 2036. On 15 September the 10-to-30-year TIPS operation filled for the first time.

cpi_plumbing.py is what TIPS got paid on through the October 2025 gap. BLS never collected October prices. The Treasury's fallback (31 CFR 356, Appendix B) gave 325.604 for October, November came in at 324.122, so TIPS principal fell 0.46% over January 2026. BLS's carry-forward held the CPI level down 0.09% to 0.20% from November to March, using the counterfactuals in BLS's own Monthly Labor Review and December 2025 weights. It also lists LTPZ's distributions, which follow the reference CPI.

debt_management.py tests whether long nominal buyback days move breakevens (daily data since January 2024; -0.13 bp per $1bn on the 30-year breakeven, t -1.48, so suggestive only), splits the 30 September to 1 December move, and shows TIPS shrinking as a share of marketable debt.

etf_mechanics.py shows the index rule from the summary prospectus, last February's roll in the N-PORT holdings (2041 out, 2056 in), and when the 2042 falls out against the new 30-year auction date.

two_source_checks.py checks the load-bearing numbers against a second file each (Cleveland file vs FRED, auction results vs allotments, MSPD table 1 vs table 3, Fiscal Data vs the TreasuryDirect results XML, and so on).

chart_data.py writes the tables behind each chart to results/charts/.
chart_data_extra.py writes three more: the TIPS curve on 4 Dec with every bond, my fitted zero curve and its forward curve, and the 2037-39 hole (results/chart_curve_hole.csv); the Dec 2024 to Nov 2026 split of the forward into nominal and breakeven on the Fed Board curves (results/chart_decomposition.csv); and every month since 2003, forward at the start against the next three years of TIPS minus cash, by what the Fed was doing (results/chart_signal_scatter.csv). It also prints the checks: 9 top-tenth starts, 7 with the Fed cutting and 2 on hold, none hiking; the highest forward with the Fed hiking was 2.82%.

check_numbers.py goes through the numbers I quote in the article and checks each one against the script output.

## Sources

- LTPZ Form N-PORT filings, PIMCO ETF Trust (CIK 1450011, series S000026343): https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0001450011&type=NPORT-P
- 30 September 2026 filing: https://www.sec.gov/Archives/edgar/data/1450011/000141036826126161/primary_doc.xml
- NY Fed SOMA TIPS holdings, 2 December 2026: https://markets.newyorkfed.org/api/soma/tsy/get/tips/asof/2026-12-02.json
- Treasury auction results: https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query
- Philadelphia Fed SPF, median 10-year CPI: https://www.philadelphiafed.org/-/media/frbp/assets/surveys-and-data/survey-of-professional-forecasters/data-files/files/median_cpi10_level.xlsx
- FRED series (DFII10, DFII20, DFII30, DGS1, DGS10, DGS20, DGS30, T5YIE, T5YIFR, T10YIE, CPIAUCNS, CPIAUCSL, PCEPI, PCEPILFE, FEDTARMDLR, FEDTARMD, PCECTPIMD, GDPPOT, DCOILBRENTEU, DFEDTARU): https://fred.stlouisfed.org/graph/fredgraph.csv?id=DFII30 and so on
- Cleveland Fed inflation expectations (model uses Treasury yields, inflation swaps, CPI and surveys): https://www.clevelandfed.org/indicators-and-data/inflation-expectations
- NY Fed primary dealer statistics, TIPS positions by maturity: https://markets.newyorkfed.org/api/pd/get/PDPOSTIPS-L2.json (and -G2, -G6L11, -G11), nominal coupons (PDPOSGSC-L2, -G2L3, -G7L11, -G11L21, -G21), bills (PDPOSGS-B), TIPS repo and reverse repo (PDSORA-UTSTTOT, PDSIRRA-UTSTTOT)
- TLT Form N-PORT filings, iShares Trust (CIK 1100663, series S000004360): https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=S000004360&type=NPORT-P
- TLT effective duration and yield to maturity, 4 December 2026: https://www.ishares.com/us/products/239454/ishares-20-year-treasury-bond-etf
- LTPZ and TLT total returns: Seeking Alpha price and dividend history, monthly since September 2009 (data/other/ltpz_tlt_total_return_monthly.csv)
- Monthly NAV returns from every LTPZ and TLT N-PORT filing since 2019 (data/other/nport_monthly_nav_returns.csv)
- iShares TLH effective duration, 4 December 2026: https://www.ishares.com/us/products/239453/ishares-1020-year-treasury-bond-etf
- Treasury end-of-day prices for all marketable securities (FedInvest historical prices): https://www.treasurydirect.gov/GA-FI/FedInvest/selectSecurityPriceDate
- TIPS reference CPI on each bond's dated date: https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/tips_cpi_data_summary
- NY Fed SOMA TIPS holdings, month-end Wednesdays: https://markets.newyorkfed.org/api/soma/tsy/get/tips/asof/2026-12-02.json (and earlier dates)
- Bank of England UK yield curves (inflation spot curve): https://www.bankofengland.co.uk/statistics/yield-curves
- Hu, Pan and Wang, Noise as Information for Illiquidity, Journal of Finance 2013: https://www.nber.org/papers/W16468
- Treasury auction results for every TIPS ever issued (CUSIP, coupon, maturity): https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query
- 26 CFR 1.1275-7, inflation-indexed debt instruments: https://www.law.cornell.edu/cfr/text/26/1.1275-7
- Treasury investor class auction allotments, coupons: https://home.treasury.gov/data/investor-class-auction-allotments
- Monthly Statement of the Public Debt, table 1: https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/debt/mspd/mspd_table_1
- Quarterly refunding statement, 4 November 2026: https://home.treasury.gov/news/press-releases/sb0678
- Treasury buyback operations: https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/buybacks_operations
- 15 September 2026 TIPS buyback results: https://www.treasurydirect.gov/instit/annceresult/press/preanre/2026/BBR_20260915174000.xml
- Tentative buyback schedule, November 2026 refunding: https://home.treasury.gov/system/files/221/Tentative-Buyback-Schedule.pdf
- BLS, 2025 shutdown impact on the CPI (FAQ): https://www.bls.gov/cpi/additional-resources/2025-federal-government-shutdown-impact-cpi-faq.htm
- BLS Monthly Labor Review, Counterfactual imputation approaches for the housing component of the October 2025 CPI: https://www.bls.gov/opub/mlr/2026/article/counterfactual-imputation-approaches-for-the-housing-component-of-the-october-2025-cpi.htm
- BLS relative importance, December 2025: https://www.bls.gov/cpi/tables/relative-importance/2025.htm
- 31 CFR Part 356, Appendix B (TIPS fallback index): https://www.ecfr.gov/current/title-31/subtitle-B/chapter-II/subchapter-A/part-356/appendix-Appendix%20B%20to%20Part%20356
- Treasury TIPS CPI data: https://fiscaldata.treasury.gov/datasets/tips-cpi-data/
- LTPZ summary prospectus, 27 October 2026: https://www.sec.gov/Archives/edgar/data/1450011/000119312526434031/d128009d497k.htm
- Treasury tentative auction schedule: https://home.treasury.gov/system/files/221/Tentative-Auction-Schedule.pdf
- Fleckenstein, Longstaff and Lustig, The TIPS-Treasury Bond Puzzle, Journal of Finance 2014: https://ideas.repec.org/a/bla/jfinan/v69y2014i5p2151-2197.html
- FOMC statement, 29 October 2025 (end of QT on 1 December): https://www.federalreserve.gov/newsevents/pressreleases/monetary20251029a.htm

The CSVs in data/ are the files as I pulled them on 8 December 2026.

## Things to be careful with

The yields and durations are mine. N-PORT gives the fund's market value and principal for each bond, I back out the real yield with the usual semiannual convention. The marks are a pricing vendor's.

"Now" for LTPZ means the 30 September yields moved by the average change in the 20- and 30-year real yields since. It's an estimate.

The 12-month grid ignores roll-down and assumes a parallel move in real yields.

The SPF test has overlapping ten-year windows. 55 quarters is really about four episodes, and the 2014 to 2016 starts get help from the 2021-22 inflation surge.

The Cleveland gap is against a model, and its expected inflation partly comes from surveys. I compare a 10-year gap with 20- and 30-year bonds. At 30 years I only have the model's expected inflation, no risk premium, so treat that one as a floor.

Dealer positions are net and mostly short TIPS. The data doesn't say why dealers hold them, and hedges in swaps or futures don't show up in it.

The attribution holds each fund's start-of-year bonds all year and ignores rebalancing. TLT's start comes from its 30 November 2025 filing rolled to 31 December on the curve, which is why its model misses by 0.5.

The backtest holds the 82/18 split fixed. LTPZ's duration was higher when real yields were near zero, so in those years the switch wasn't exactly duration-matched. The rebuild uses a 20-year par bond and a month-average inflation accrual. Overlapping months make the counts look bigger than the number of real episodes, which is about five.

FedInvest prices are Treasury's end-of-day marks. Against LTPZ's own N-PORT marks on 30 September they sit about 0.3 points lower on every long bond, so relative value is unchanged. The curve fit uses bonds with more than three years left, because CPI seasonality distorts the short end.

The UK curve is RPI-based and RPI is being aligned to CPIH from 2030, so I only compare changes.

The three paths and their probabilities are my judgement. The P&L formula is simple on purpose and leaves out convexity.

The episode table has five finished episodes. That's a small sample, and the first one starts with the data in January 2003. The seasonal CPI path in switch_trade.py uses 2010 to 2025 without 2020 to 2022, and the carry figures depend on it.

The cost to the Treasury is expected cost, (expected CPI minus breakeven) times what's outstanding. It's not a realised number.

The buyback capacity numbers are maximums. The Treasury often takes less, and its stated aim for the programme is liquidity.

LTPZ's distribution history is from Seeking Alpha's dividend page, transcribed by hand. I couldn't get a second source for it.

The CPI understatement uses BLS's research counterfactuals, which BLS says are for research only, times December 2025 weights. It's a range, not a number.

The Fed's real neutral rate here is just the longer-run dot minus 2%. That's a shortcut.

October 2025 CPI was never published (government shutdown), so one quarter, 2015 Q4, drops out of the SPF test.

## Corrections

None so far.
