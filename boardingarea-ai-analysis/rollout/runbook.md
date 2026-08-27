# BA-3.1 Rollout Runbook

Generated from boardingarea_robots_audit_v3.xlsx and BoardingArea_POLICY_BA-3.1_files.zip (cross-checked: 100 sites in both, 0 discrepancies).

**Method column is advisory.** Deployment is partly manual (Cyberduck, the Yoast file editor, or a WP file-manager plugin depending on the site); Phase 3 verifies the live file regardless of how it got there. Track progress in runbook.csv's `deployed` column.

## Pile sizes

- **SKIP**: 2
- **HOLD**: 3
- **CLOUDFLARE-DASHBOARD**: 1
- **MANUAL-AIOSEO**: 4
- **SFTP-CYBERDUCK**: 90

SFTP-CYBERDUCK rows are ordered worst grade first (F, D, C, B, then A refreshes).

## SKIP

| site | grade | assignee | notes |
|---|---|---|---|
| onemileatatime.com | A | — | do_not_touch is set; never touch this property |
| theshutterwhale.com | A | — | Squarespace controls robots.txt; file cannot be deployed; blogger would have to change platform settings (verified: current file starts with '# Squarespace Robots Txt') |

## HOLD

| site | grade | assignee | notes |
|---|---|---|---|
| duocaish.com | F | — | blogger conversation required before overwriting their custom file; their bad-bot rules are preserved in the proposed file's S4, but they get asked first |
| voyageavance.global | A | Rebecca | HOLD-pending-Rebecca: membership unconfirmed |
| www.viajeromillero.com | A | Rebecca | HOLD-pending-Rebecca: membership unconfirmed |

## CLOUDFLARE-DASHBOARD

| site | grade | assignee | notes |
|---|---|---|---|
| www.coworkaholic.com | C | Rebecca | HOLD-pending-Rebecca: membership unconfirmed. robots.txt is Cloudflare-managed; edits go in the Cloudflare zone, not the server |

## MANUAL-AIOSEO

| site | grade | assignee | notes |
|---|---|---|---|
| altitudeyes.com | C | Rebecca | AIOSEO has no raw robots editor; Rebecca has the workaround. Crawl-delay present (Google ignores; belongs at the CDN, not here) — 10s; AI-bot groups don't match network AI_POLICY='block_training'; One of several declared sitemaps is dead (another one works) — https://altitudeyes.com/sitemap.rss |
| travelwithgrant.boardingarea.com | C | Rebecca | AIOSEO has no raw robots editor; Rebecca has the workaround. needs_manual_review flagged. Crawl-delay present (Google ignores; belongs at the CDN, not here) — 10s; AI-bot groups don't match network AI_POLICY='block_training'; One of several declared sitemaps is dead (another one works) — https://travelwithgrant.boardingarea.com/sitemap.rss |
| techfortravel.co.uk | A | Rebecca | AIOSEO has no raw robots editor; Rebecca has the workaround. needs_manual_review flagged. AI-bot groups don't match network AI_POLICY='block_training' |
| www.rikumiley.com | A | Rebecca | AIOSEO has no raw robots editor; Rebecca has the workaround. AI-bot groups don't match network AI_POLICY='block_training' |

## SFTP-CYBERDUCK

| site | grade | assignee | notes |
|---|---|---|---|
| youare.travel | F | Sean | needs_manual_review flagged. Blocks /wp-content/ or /wp-includes/ (Google can't render CSS/JS) — /wp-includes/, /wp-content/plugins/; Crawl-delay present (Google ignores; belongs at the CDN, not here) — 10s; Crawl-delay outside any User-agent group (syntactically meaningless); AI-bot groups don't match network AI_POLICY='block_training' |
| heelsfirsttravel.boardingarea.com | D | Sean | AI-bot groups don't match network AI_POLICY='block_training'; Declared sitemap is unreachable / not XML (even after redirects) and no other declared sitemap works — https://heelsfirsttravel.boardingarea.com/sitemap_index.xml |
| lechicgeek.boardingarea.com | D | Sean | AI-bot groups don't match network AI_POLICY='block_training'; Declared sitemap is unreachable / not XML (even after redirects) and no other declared sitemap works — https://lechicgeek.boardingarea.com/sitemap.xml |
| loyaltytraveler.boardingarea.com | D | Sean | AI-bot groups don't match network AI_POLICY='block_training'; Declared sitemap is unreachable / not XML (even after redirects) and no other declared sitemap works — https://loyaltytraveler.boardingarea.com/sitemap_index.xml |
| modhop.com | D | Sean | AI-bot groups don't match network AI_POLICY='block_training'; No Sitemap: line |
| wingtips.co.uk | D | Sean | Crawl-delay present (Google ignores; belongs at the CDN, not here) — 10s; AI-bot groups don't match network AI_POLICY='block_training'; No Sitemap: line |
| atxjetsetter.com | B | Sean | Crawl-delay present (Google ignores; belongs at the CDN, not here) — 10s; Crawl-delay outside any User-agent group (syntactically meaningless); AI-bot groups don't match network AI_POLICY='block_training' |
| economondo.com | B | Sean | Crawl-delay present (Google ignores; belongs at the CDN, not here) — 10s; Crawl-delay outside any User-agent group (syntactically meaningless); AI-bot groups don't match network AI_POLICY='block_training' |
| fromthetraytable.com | B | Sean | Crawl-delay present (Google ignores; belongs at the CDN, not here) — 10s; Crawl-delay outside any User-agent group (syntactically meaningless); AI-bot groups don't match network AI_POLICY='block_training' |
| joshtrips.com | B | Sean | Crawl-delay present (Google ignores; belongs at the CDN, not here) — 10s; Crawl-delay outside any User-agent group (syntactically meaningless); AI-bot groups don't match network AI_POLICY='block_training' |
| pointsmath.com | B | Sean | needs_manual_review flagged. Crawl-delay present (Google ignores; belongs at the CDN, not here) — 10s; Crawl-delay outside any User-agent group (syntactically meaningless); AI-bot groups don't match network AI_POLICY='block_training' |
| travelpointsplaybook.com | B | Sean | Crawl-delay present (Google ignores; belongs at the CDN, not here) — 10s; Crawl-delay outside any User-agent group (syntactically meaningless); AI-bot groups don't match network AI_POLICY='block_training' |
| viewsbygateaccess.com | B | Sean | Crawl-delay present (Google ignores; belongs at the CDN, not here) — 10s; Crawl-delay outside any User-agent group (syntactically meaningless); AI-bot groups don't match network AI_POLICY='block_training' |
| andystravelblog.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| angelinatravels.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| baldthoughts.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| blog.frequentflyerbonuses.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| blog.wandr.me | A | Sean | Blocks retired AI tokens (anthropic-ai / CLAUDE-WEB / FacebookBot) — dead lines — FacebookBot; Blocks AI SEARCH/answer bots — forfeits citations in ChatGPT/Perplexity/Claude answers (advisory only, not scored) — ChatGPT-User |
| cboardinggroup.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| dealswelike.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| economyclassandbeyond.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| eyeoftheflyer.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| flyanddine.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| flymiler.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| flywithmoxie.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| frequentlyflying.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| frequentmiler.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| fromhomeandback.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| grabamile.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| hawaiicalling.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| ingenierodemillas.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| johnthewanderer.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| liveandletsfly.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| livefromalounge.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| magicofmiles.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| michaelwtravels.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| mikeabordo.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| milesforfamily.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| milesquest.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| milestogo.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| milestomemories.com | A | Sean | needs_manual_review flagged. AI-bot groups don't match network AI_POLICY='block_training' |
| monkeymiles.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| moredotsmorelines.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| nerdkatravel.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| nomascoach.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| nonstoppoints.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| nowboarding.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| noworkalltravel.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| outandout.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| pinterpoin.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| pizzainmotion.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| planelyalex.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| planensimple.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| pointalize.com | A | Sean | needs_manual_review flagged. AI-bot groups don't match network AI_POLICY='block_training' |
| pointmetotheplane.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| pointshogger.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| pointsmag.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| pointsmilesandbling.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| pointsmilesandmartinis.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| pointstobemade.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| pontospravoar.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| prior2boarding.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| rapidtravelchai.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| runningwithmiles.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| samchui.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| svenblogt.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| thealviator.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| thebulkheadseat.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| thegatewithbriancohen.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| thepointsoflife.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| thetakeoffnap.com | A | Sean | needs_manual_review flagged. AI-bot groups don't match network AI_POLICY='block_training' |
| thetravelersclub.boardingarea.com | A | Sean | needs_manual_review flagged. AI-bot groups don't match network AI_POLICY='block_training' |
| thetravelsisters.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| travelingformiles.com | A | Sean | needs_manual_review flagged. AI-bot groups don't match network AI_POLICY='block_training' |
| travelupdate.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| ultimallamada.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| viewfromthewing.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| wetravelthere.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| wildabouttravel.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| willrunformiles.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| www.2paxfly.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| www.bougiemiles.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| www.godsavethepoints.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| www.offthebeatenpoints.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| www.paddleyourownkanoo.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| www.pointswithacrew.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| www.travelafterfive.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| www.travelcodex.com | A | Sean | needs_manual_review flagged. AI-bot groups don't match network AI_POLICY='block_training' |
| youhavebeenupgraded.boardingarea.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
| yourmileagemayvary.com | A | Sean | AI-bot groups don't match network AI_POLICY='block_training' |
