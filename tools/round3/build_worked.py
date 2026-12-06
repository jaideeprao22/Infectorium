# Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
# What worked: the measles-rubella (MR) catch-up campaign was rolled out state by state in 2017-2019.
# Staggered difference-in-differences on IDSP outbreak reports: for each early cohort, change in measles and rubella outbreak
# reports from the 3 years before its campaign to the year after, against the same change in states not yet vaccinated.
# Ratio of rate ratios, with a state-level bootstrap interval. Sources for the rollout dates are listed in SOURCES below.
import json, os, random, collections, math

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OB = json.load(open(os.path.join(ROOT, 'site', 'data', 'outbreaks_IND.json')))
OUT = os.path.join(ROOT, 'site', 'data', 'worked_IND.json')
COHORT = {2017: ['Tamil Nadu', 'Karnataka', 'Goa', 'Lakshadweep', 'Puducherry',                 # phase 1, Feb 2017
                 'Andhra Pradesh', 'Chandigarh', 'Dadra and Nagar Haveli and Daman and Diu', 'Himachal Pradesh', 'Kerala', 'Telangana', 'Uttarakhand'],  # phase 2, Aug 2017
          2018: ['Arunachal Pradesh', 'Odisha', 'Andaman and Nicobar Islands', 'Manipur', 'Mizoram', 'Haryana', 'Punjab', 'Gujarat']}  # by July 2018
SOURCES = ['Phase 1 (Feb 2017) and phase 2 (Aug 2017) states: Vikaspedia, MR vaccination campaign; WHO India statement, 11 July 2017.',
           'States rolled out by July 2018: Lok Sabha unstarred question 1840, 27 July 2018.',
           'All other states: campaign in late 2018-2019 (CDC MMWR 2022;71(50): SIAs completed in 34 of 36 states during 2017-2019); used as not-yet-vaccinated comparison up to 2018.']


def main():
    D, S = OB['diseases'], OB['states']
    target = {D.index(x) for x in ('Measles', 'Rubella') if x in D}
    late = [s for s in S if s not in COHORT[2017] + COHORT[2018]]
    cnt = collections.Counter((S[r[0]], r[7]) for r in OB['rows'] if r[2] in target)
    allc = collections.Counter((S[r[0]], r[7]) for r in OB['rows'])  # all outbreak reports: a check on reporting effort

    def rr(states, pre, post, c):
        a = sum(c[(s, y)] for s in states for y in pre) / len(pre)
        b = sum(c[(s, y)] for s in states for y in post) / len(post)
        return (b + 0.5) / (a + 0.5)

    results = []
    for g, pre, post, ctrl in ((2017, [2014, 2015, 2016], [2018], COHORT[2018] + late), (2018, [2015, 2016, 2017], [2018], late)):
        # for the 2018 cohort, 2018 is the campaign year itself; the comparison is still valid against states not yet vaccinated
        tr = COHORT[g]
        est = rr(tr, pre, post, cnt) / rr(ctrl, pre, post, cnt)
        effort = rr(tr, pre, post, allc) / rr(ctrl, pre, post, allc)
        random.seed(1); boots = []
        for _ in range(2000):
            t = [random.choice(tr) for _ in tr]; c = [random.choice(ctrl) for _ in ctrl]
            boots.append(rr(t, pre, post, cnt) / rr(c, pre, post, cnt))
        boots.sort()
        results.append({'cohort': g, 'states': tr, 'pre': pre, 'post': post, 'ratio': round(est, 2), 'lo': round(boots[50], 2), 'hi': round(boots[1949], 2),
                        'effort_ratio': round(effort, 2), 'treated_pre': sum(cnt[(s, y)] for s in tr for y in pre), 'treated_post': sum(cnt[(s, y)] for s in tr for y in post),
                        'ctrl_pre': sum(cnt[(s, y)] for s in ctrl for y in pre), 'ctrl_post': sum(cnt[(s, y)] for s in ctrl for y in post)})
    yearly = {y: sum(cnt[(s, y)] for s in S) for y in sorted({r[7] for r in OB['rows']})}
    fmt = lambda r: f"<li><b>States vaccinated in {r['cohort']}</b> ({len(r['states'])}): measles and rubella outbreak reports changed by a factor of <b>{r['ratio']}</b> (95% interval {r['lo']}–{r['hi']}) relative to states not yet vaccinated, from {r['pre'][0]}–{r['pre'][-1]} to {r['post'][0]}. <span class=\"gSrc\">{r['treated_pre']}→{r['treated_post']} reports in these states, {r['ctrl_pre']}→{r['ctrl_post']} in the comparison states. All-disease reporting changed by {r['effort_ratio']} in the same comparison.</span></li>"
    spark = ''.join(f'<i style="height:{max(2, 22 * v / max(yearly.values()))}px" title="{y}: {v}"></i>' for y, v in yearly.items())
    html = (f"<span class=\"gTag\" style=\"background:#22c55e;color:#111\">What worked</span><h3>The measles-rubella campaign, 2017–2019</h3>"
            f"<p>India vaccinated about 324 million children against measles and rubella state by state. Because states started in different years, the ones not yet reached act as a comparison for those that were.</p>"
            f"<ol class=\"gBrief\">{''.join(fmt(r) for r in results)}</ol>"
            f"<p>Measles and rubella outbreak reports per year, {min(yearly)}–{max(yearly)}: <span class=\"pSpark\">{spark}</span></p>"
            f"<p class=\"gSmall\">A factor below 1 means fewer outbreak reports than expected from the comparison states. Outbreak reports reflect testing and reporting as well as disease; the all-disease factor shows whether reporting effort shifted in the same states. Rollout dates: {' '.join(SOURCES)}</p>")
    json.dump({'results': results, 'yearly': yearly, 'sources': SOURCES, 'html': html}, open(OUT, 'w'), separators=(',', ':'))
    for r in results:
        print(r['cohort'], r['ratio'], (r['lo'], r['hi']), 'effort', r['effort_ratio'], r['treated_pre'], r['treated_post'], r['ctrl_pre'], r['ctrl_post'])
    print(yearly)


if __name__ == '__main__':
    main()
