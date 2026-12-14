"""Generate the highlighted editorial review from the pinned v1 manuscript."""

from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import re

from docx import Document
from docx.enum.text import WD_COLOR_INDEX
from docx.oxml.ns import qn
from docx.shared import Pt

from revisar_v1 import find


HERE = Path(__file__).resolve().parent
SOURCE = HERE / "Paper37_IJCOPI_v1_extendida.docx"
SOURCE_HASH = "9264ce34e64cfac4208d7ebec179251da2e80357700dfe62c5d807e288623dbe"
OUTPUT = HERE / "Paper37_IJCOPI_v2_revision_editorial.docx"

ABSTRACT = (
    "We extended a dimensional warehouse for municipal public works with a lakehouse "
    "for official records. The prototype uses ten dimensions, five with Type 2 "
    "history, two fact tables and a REST API. The extension processes nine official "
    "files, including six annual reports on federally funded projects for 2020–2025. "
    "DuckDB reads Iceberg tables in S3-compatible storage, and PostgreSQL adds "
    "1,537,019 project-year rows in a new fact table. Seven paired queries produced "
    "matching hashes after standardising their outputs. In this workload, DuckDB "
    "over gold Parquet files was faster on national aggregations, while PostgreSQL "
    "was faster on two queries restricted to a state or municipality. In a separate "
    "simulation, combining a work-type cost threshold with a physical–financial "
    "progress check raised precision from .462 to .511 and recall from .351 to .411. "
    "The official records enable descriptive analysis and screening for review."
)

REVISIONS = {
    "Transparency in the management": (
        "The records for a municipal work accumulate as it proceeds: the initial budget, "
        "changes of contractor, periodic progress reports, payments and photographs. An "
        "audit may ask when a change was recorded, which work it affected or how the "
        "recorded budget evolved. The warehouse keeps versions of selected attributes "
        "alongside audit events after the operational records change."
    ),
    "The lakehouse paradigm": (
        "The conference prototype kept structured records in a dimensional warehouse and "
        "linked photographs stored as objects. Armbrust et al. (2021) describe how the same "
        "kind of object storage can hold structured tables with schema controls and "
        "versioned reads. Here we apply that pattern to federal reports (Section 8). "
        "The lake retains the input files and the tables derived from them. Three "
        "additional PostgreSQL tables expose the resulting project histories to SQL "
        "clients that already use the warehouse. This arrangement lets us compare "
        "the two stores on a common workload without changing the prototype's original schema."
    ),
    "This extended version keeps that design": (
        "The extension ingests 2020–2025 records on federally funded projects reported "
        "to the Secretaría de Hacienda y Crédito Público (SHCP, Ministry of Finance and "
        "Public Credit; SHCP, n.d.) across Mexico's 32 federal entities. The 2020 Census "
        "(INEGI, n.d.-a) and the 2020 social deprivation index (Consejo Nacional de "
        "Evaluación de la Política de Desarrollo Social [CONEVAL], n.d.) supply population "
        "and deprivation measures. The 2023 census of municipal governments (INEGI, n.d.-b) "
        "provides a second source for comparing 2022 contract counts. The extension also "
        "retests the synthetic alert rule with a work-type cost criterion and a "
        "physical–financial progress check, projects State of Mexico records to the Open "
        "Contracting for Infrastructure Data Standard and an RDF graph, and documents three "
        "corrections to the conference article (Section 7.7)."
    ),
    "The contribution is threefold": (
        "The prototype links a dimensional warehouse, object storage for evidence and a "
        "REST API. An audit event is stored at transaction grain. A monthly snapshot supports "
        "portfolio queries, and the map connects a work to its community, budget and proposals "
        "(RQ1–RQ2). The detection experiment assigns causes in the simulator and tests whether "
        "the alert rule can recover them from observed values (RQ3). The extension evaluates "
        "the work-type cost criterion on its own and then with the progress-gap check "
        "added. Its official-data component loads an additive PostgreSQL schema and "
        "compares seven published query pairs against DuckDB over the lake outputs (RQ4)."
    ),
    "Armbrust et al. (2021) define": (
        "Armbrust et al. (2021) describe an analytical architecture that combines open "
        "object storage with the transaction guarantees and schema controls expected of a "
        "warehouse. Armbrust et al. (2020) demonstrate the table-format mechanism in Delta "
        "Lake, including versioned reads over object storage. This extension uses Apache "
        "Iceberg for the corresponding role (Section 8). Barreto et al. (2021) describe "
        "geospatial workloads that combine raster and vector data in a lakehouse. Our "
        "pipeline operates on structured project records and their georeferences. It keeps "
        "photographs as individual objects and accesses them through evidence links."
    ),
    "The conference prototype used PostgreSQL/Supabase": (
        "The conference design specifies PostgreSQL on Supabase for dimensional data and "
        "Cloudflare R2 for binary evidence. The API records evidence metadata and database "
        "triggers link that metadata to the warehouse. The extension uses SeaweedFS and "
        "DuckDB to query Iceberg without Spark. Section 9.1 reports paired query timings "
        "on gold Parquet and PostgreSQL. Section 9.2 reports separate Iceberg checks."
    ),
    "Knowledge graphs (KGs) have proven": (
        "Hogan et al. (2021) survey methods for combining heterogeneous data in knowledge "
        "graphs. KnowWhereGraph integrates human and environmental data so that a spatial "
        "question can draw on multiple sources, with an emphasis on findability and reuse "
        "(Janowicz et al., 2022). In Zaragoza, a municipal graph links infrastructure, "
        "public services and demographic records (Espinoza-Arias et al., 2020). Rajabi et "
        "al. (2023) demonstrate a construction workflow for Semantic Web datasets using "
        "open government data. These studies motivate two parts of our design: explicit "
        "links between records in the warehouse and an RDF projection for external queries."
    ),
    "Our geospatial map adopts": (
        "The municipal map follows foreign keys from a work to its community, budget and "
        "proposals, with links to reports and photographs (Section 6). The extension "
        "materialises a separate RDF projection for the State of Mexico. It exposes "
        "the chain of project versions in SPARQL and "
        "compares five graph queries with their SQL equivalents (Section 8.3)."
    ),
    "A directly relevant body of practice": (
        "The Open Contracting for Infrastructure Data Standard (OC4IDS; Open Contracting "
        "Partnership & CoST – The Infrastructure Transparency Initiative, n.d.) specifies "
        "a JSON schema for publishing project and contract information over the "
        "infrastructure lifecycle. A warehouse using versioned records can supply values "
        "for that disclosure, provided the source files contain them. Section 8.3 maps "
        "the State of Mexico investment records to OC4IDS, validates each projected project "
        "against the schema and reports how many top-level fields the source records "
        "populate. This distinguishes schema compliance from coverage. A valid projection "
        "can still omit details that the reporters did not supply."
    ),
    "Four bodies of work bear directly": (
        "Spatial OLAP combines multidimensional queries with map navigation (Rivest et al., "
        "2005). In our prototype, the warehouse groups records by administrative keys "
        "and the map plots coordinates from the work records. Faisal and Sarwar (2014) describe "
        "ways to handle slowly changing dimensions. We assign Type 2 to entities whose "
        "earlier attributes can change the interpretation of an audit event. Ambituuni "
        "(2026) examines why disclosure alone may have limited effects on accountability. "
        "Fazekas and Kocsis (2020) use indicators to study procurement risk. In our "
        "application, a budget outlier identifies a record for review. Villa "
        "Vargas et al. (2026) consolidate official Mexican datasets for seismic-risk "
        "analysis. This study applies a comparable consolidation workflow to federal "
        "public-works reporting, with checks on annual files, versions and the trace "
        "from a published record back to its source."
    ),
    "The cited semantic-web systems": (
        "The cited systems provide examples of linked records across datasets "
        "(Espinoza-Arias et al., 2020; Janowicz et al., 2022; Rajabi et al., 2023). "
        "Here the case study tests whether one implementation can retain the version "
        "history used in budget audits and expose the associated records through "
        "relational and interchange formats."
    ),
    "The released presentation layer": (
        "The runnable application serves role workspaces through HTML, CSS and JavaScript "
        "pages that call the REST API. The analytical endpoints under /api/analitica read "
        "warehouse views, including the alerts described in Section 3.5. The conference "
        "viewer in Fig. 3 reads a frozen synthetic dataset in the browser. In the runnable "
        "application, the map endpoints and the analytical endpoints use separate read "
        "paths. Section 10.2 describes how their results can diverge."
    ),
    "The module is stateless": (
        "The module reads three views without storing a separate alert history. "
        "v_delayed_works returns works flagged for delay in the latest period available "
        "in the warehouse, with days of slippage. v_audit_alerts applies a CASE expression "
        "to label audit events in five categories. v_anomalies_detection applies the "
        "C1–C3 predicates to work–month rows. The detection experiment in Section 7.4 "
        "tests those three predicates on simulated work-periods."
    ),
    "fact_work_monthly has a grain": (
        "fact_work_monthly stores one row per work and calendar month. The row "
        "holds the total budget, accumulated cost, remaining balance, percentage "
        "executed, physical progress, counts of reports and images, and the delay flag "
        "with days of slippage. A work's accumulated cost at the close of a reporting "
        "window comes from its last snapshot in that window. Summing that field across "
        "earlier months would count the same expenditure repeatedly. The grain permits "
        "summing across works once a common reporting period has been selected. "
        "This period selection differs from an audit-event query. There the unit is "
        "an action such as a progress report, and a count can include several actions "
        "for the same work and month."
    ),
    "The SCD 2 dimensions": (
        "Five dimensions retain Type 2 history (Kimball & Ross, 2013): works, regions, "
        "companies, staff and budget. Each version includes effective_date, "
        "expiration_date and is_current. Audit events retain the dimension keys "
        "assigned when the actions are recorded."
    ),
    "Three representative use cases": (
        "When an approved budget changes, dim_budget closes the previous version and "
        "opens the new one. The earlier version remains available when reviewing "
        "the spending history. The same design can retain company attributes associated "
        "with progress reported before a contractor change, provided the events carry the "
        "corresponding references. A work's earlier territorial attributes also remain "
        "available in dim_region after the region's recorded attributes change. The "
        "history is limited to changes captured by the operational system and to the "
        "dimension attributes the warehouse versions."
    ),
    "The remaining five do not version": (
        "dim_time and dim_event_type are fixed Type 0 catalogues. Three dimensions use "
        "Type 1 updates. In dim_source, running totals such as works financed and amount "
        "assigned are overwritten. dim_citizen and dim_proposal also retain current "
        "attributes. Limiting the history of these entities reduces retention of superseded "
        "personal information. Whether a work's proposal or vote was recorded can still "
        "be studied through audit events at their own grain. The repository check "
        "scripts/verificar_scd.py tests the declared classification of five Type 2, "
        "three Type 1 and two Type 0 dimensions."
    ),
    "The object layer uses Cloudflare R2": (
        "The reference design uses Cloudflare R2 as an S3-compatible destination for "
        "JPEG and PNG evidence. The path prefix in Equation (1) groups a work's objects "
        "by reporting period. The API registers a metadata row so the work record can "
        "retrieve the corresponding evidence link. Administrative queries in the "
        "conference design use structured warehouse records. The open-table-format "
        "approach described by Armbrust et al. (2020) is used in Section 8 for the "
        "separate federal project lake, which we tested on SeaweedFS. The setup allows "
        "the storage engine for structured public records to be evaluated independently "
        "of the image upload path."
    ),
    "The result does not flatter": (
        "On the seeded portfolio, the delayed-works view averaged 2 ms and an insert "
        "that fired the Type 2 synchroniser averaged 0.1 ms. The API endpoint "
        "/api/public/obras averaged 566 ms while returning the full portfolio in one "
        "response. With two synchronous workers, sustained throughput was 3.4 requests "
        "per second. These are separate measurements of database operations and HTTP "
        "delivery. The test did not profile the endpoint by stage, so it cannot attribute "
        "the response time to query execution, serialisation or transmission individually. "
        "Pagination would change the size of a response and could be tested with the "
        "same workload. The reference run did not include map load, gallery rendering "
        "or network access to Cloudflare R2."
    ),
    "The seeded warehouse holds": (
        "The seeded warehouse contains 1,247 works in 55 communities, with a total "
        "budget of MXN 127.4 million. It holds 55,740 audit events (Section 4.1), "
        "2,156 proposals and 8,723 votes. Summing the evidence counters over the "
        "monthly rows gives 3,421. The benchmark does not use that count as an "
        "inventory of files in object storage."
    ),
    "This audit measures the delivery": (
        "Lighthouse loaded the published static page and measured its browser behaviour. "
        "The run did not call the Flask API or issue SQL queries. Section 7.2 measures "
        "the database and API independently on the seeded portfolio."
    ),
    "Generator. Anomalies are now": (
        "Generator. For each simulated work, the generator draws a contract price, "
        "planned duration and productivity. Seasonal and remoteness effects alter "
        "execution. Payment follows progress with an advance, lag and noise. The five "
        "injected causes are an inflated award price, a low-productivity contractor, "
        "payments ahead of execution, stopped work and a project that is contracted "
        "and paid for but never built. The cause is assigned to the work and is kept "
        "as a label for evaluation. The detector receives only the observed costs, "
        "delays and progress. Because the distributions overlap, a labelled work can "
        "have ordinary-looking records, and a work without an injected cause can "
        "meet an alert criterion."
    ),
    "Where it fails.": (
        "Recall by cause. The rule recovers low-productivity contractors at .548 ± .059, "
        "ghost works at .474 ± .024 and stopped works at .386 ± .012. Recall falls to "
        ".093 ± .051 for overpricing and .061 ± .034 for payments ahead of execution. "
        "The original C1 compares an absolute amount with its period mean. A price "
        "increase within one work type can leave the resulting amount below the "
        "cross-type threshold, for instance when an inflated school costs less than "
        "a typical road. C3 requires physical progress below 30% and financial progress "
        "above 80%. Outside those limits it ignores the size of the gap. These two "
        "failure modes motivated the comparison in Section 7.5, which separates the "
        "type-specific cost calculation from the additional progress-gap criterion. "
        "The per-cause figures are useful even when the overall alert budget is fixed. "
        "An operating point with higher aggregate recall can still return few cases "
        "of a particular cause. Because the simulation tracks those causes separately, "
        "the comparison can show which types account for the aggregate change."
    ),
    "Design. C1 compares log budget": (
        "Design. To estimate the log-budget median and median absolute deviation by work "
        "type, the simulation deduplicates the inputs by community, type, year and budget. "
        "The revised C1 divides the distance from the median by 1.4826 times the "
        "deviation plus a small constant and tests for upward outliers. C4 "
        "flags financial progress more than 30 percentage points ahead of physical "
        "progress. R1 replaces C1 and retains C2 and C3, while R2 adds C4. We evaluated "
        "thresholds 2, 2.5 and 3 across the seeds and prevalences in Section 7.4. The "
        "same five-year portfolio supplies the type statistics and the cases scored. "
        "This design represents retrospective screening of a portfolio whose records "
        "are already available. The additional seeds repeat that design with new "
        "simulated portfolios. Measuring forward-looking performance would require "
        "estimating the type distributions on prior records alone and then applying "
        "the resulting rule to later work-periods. "
        "For ranking, R1 scales the positive type z-score by 3/threshold. When C4 "
        "holds, R2 takes the larger of the R1 score and three times the progress gap "
        "divided by 30."
    ),
    "Results. At 15% prevalence, R2": (
        "Results. At the 15% prevalence setting and z > 3, replacing C1 alone (R1) "
        "gave .481 precision and .363 recall. Adding C4 (R2) increased those values "
        "to .511 and .411, compared with .462 and .351 for the conference rule "
        "(Table 2). Paired by seed, the R2 gains were .049 ± .009 in precision and "
        ".060 ± .011 in recall (approximate 95% intervals using 1.96 standard errors). "
        "Both gains were positive in every seed, and averaged .045 and .056 on new "
        "seeds 52–61. R2 obtained ROC-AUC .677 and PR-AUC .457, compared with .650 "
        "and .342 for Isolation Forest. Matched to the R2 alert budget, Isolation Forest "
        "reached .377 precision and .303 recall. R2 increased recall to .192 for "
        "overpricing, .167 for early payments and .650 for ghost works. Early payments "
        "and overpricing remained the two least-recovered causes. Lowering the cost "
        "threshold to z > 2 increased overpricing recall to .291. "
        "This change moves the operating point for all work types. It does not "
        "establish which threshold an oversight office should choose for its own "
        "case mix and review capacity."
    ),
    "The warehouse combines historical": (
        "The seeded data exercise queries for investment per inhabitant by community, "
        "budget concentration by funding source and participation rates by region. "
        "Each query joins a fact table to the dimensions required by its denominator "
        "or grouping. For example, a comparison of investment per inhabitant needs a "
        "regional population measure as well as spending. These outputs reflect the "
        "seeded input and demonstrate that the joins and aggregations run. Section 9.3 "
        "uses the published federal records for descriptive comparisons at municipal "
        "grain, with the coverage limitations applicable to those releases."
    ),
    "Figure 4 traces nine official files": (
        "Figure 4 traces six annual SHCP files and three contextual sources (SHCP, n.d.; "
        "INEGI, n.d.-a, n.d.-b; CONEVAL, n.d.). Together they contain 2,136.3 MB. The "
        "ingestion checks each file against its manifest size and SHA-256 before "
        "transforming it."
    ),
    "Bronze keeps source bytes": (
        "The bronze stage places the verified source files in S3-compatible SeaweedFS "
        "(Lu, 2025). PyIceberg (Apache Software Foundation, 2025) builds ten silver "
        "Iceberg tables, holding about 11.0 million rows. The build takes about 200 s "
        "and partitions the relevant tables by year and state. The annual snapshots "
        "carry source hashes used to trace historical reads. DuckDB (DuckDB Foundation, "
        "2025) queries Iceberg directly to write the gold Parquet outputs, one for "
        "each SQL file. This implementation does not require Spark."
    ),
    "Silver keeps what each publisher reports": (
        "Two Sonora records report amounts paid whose digits match their respective "
        "folios. Together these amounts total MXN 390.8 billion. In gold, the pipeline "
        "keeps the reported amounts in one field and sets the amounts used for sums to "
        "null. When multiple reporting periods within a year list the same folio, gold "
        "keeps the later period. An approved total can recur in successive years for "
        "the same folio, so we treat it as an annual snapshot value. Before writing "
        "silver, the pipeline excludes the observations' user field, which identifies "
        "officials. It also replaces and counts 564 bytes left undefined by the source "
        "encoding. Bronze retains the original bytes for verification."
    ),
    "The lake does not replace the warehouse": (
        "The PostgreSQL load adds three tables to the schema in Section 4. The Type 1 "
        "dim_municipality (dim_municipio) contains 2,469 municipalities with population "
        "and deprivation attributes. The Type 2 dim_federal_project (dim_proyecto_federal) "
        "stores 1,157,395 versions for 967,495 folios. The annual snapshot "
        "fact_project_year (fact_proyecto_ciclo) stores 1,537,019 project-year rows "
        "and reuses the existing time dimension. A change in status, approved amount "
        "or classification opens a new version. Of the 356,914 folios appearing in "
        "more than one year, 137,644 (38.6%) changed status and 60,696 (17.0%) changed "
        "approved amount. None changed classification. These counts follow the values "
        "recorded in consecutive releases. They do not date the underlying operational "
        "change more precisely than the release sequence permits. We compared row "
        "counts and MD5 checksums for all 34 original tables before and after the "
        "load. Both checks matched for every table."
    ),
    "Seven questions were written twice": (
        "We wrote seven queries in PostgreSQL and in DuckDB over the gold Parquet files. "
        "The queries range from national totals by year to the history of one folio. "
        "For each query, we serialised the ordered rows to UTF-8, formatted decimal "
        "and floating-point values to two places and represented null as an empty "
        "field. The SHA-256 hashes matched for all seven pairs at this output precision "
        "(Table 3). DuckDB ran five queries faster, including the national aggregations. "
        "For flags by criterion the means were 21.2 ms on DuckDB and 552.9 ms on "
        "PostgreSQL, and for the deprivation query they were 12.1 and 285.3 ms. "
        "PostgreSQL used indexes for the single-state and single-municipality queries "
        "and ran them in 12.0 and 2.4 ms, compared with 17.4 and 33.0 ms on DuckDB. "
        "For the folio history, the primary key starts with the time key and the "
        "PostgreSQL plan scans the fact table. These times apply to the plans and "
        "data layout in the tested configuration. Section 9.4 explains how the "
        "public map serves static exports of the query results."
    ),
    "Table 3. Seven questions": (
        "Table 3. Seven paired queries over PostgreSQL and DuckDB reading gold Parquet. "
        "Times are in milliseconds. The script reports the mean and uses the largest "
        "of 20 timed runs for its p95 column. One warm-up precedes each series. The "
        "serialised results of each pair had matching SHA-256 hashes."
    ),
    "The properties that justify a lakehouse": (
        "The Iceberg tests used the silver tables. A filter on one year and state "
        "planned one of the 192 project data files, or 1.3 of 109.2 MB. Each of the "
        "six snapshots returned the rows accumulated through its year. Adding a "
        "column to a test table left its data file intact. In the clean-clone rebuild, "
        "silver occupied 291.5 MB, gold 139.5 MB and the three new PostgreSQL tables "
        "753.1 MB. The uncompressed annual CSVs totalled 2,803.0 MB. The clean-clone "
        "run used a new Python environment, database and object store and finished "
        "in 569 s with the same hashes for all seven paired queries. It started "
        "with cached source files whose hashes were verified. The measured time "
        "therefore starts after source delivery."
    ),
    "Across 1,465,856 investment project-years": (
        "The annual approved-amount rule flagged 2,010 of 1,465,856 investment "
        "project-years. Per-type C1 computed a score for 1,440,470 records with "
        "usable inputs. It compares log approved cost per physical target, in nominal "
        "pesos, within each classification and unit. The calculation requires positive "
        "amounts, a target in one unit and groups of at least 30 observations. A "
        "one-sided robust z-score above 3 after rounding to three decimals flagged "
        "57,797 records, of which 491 also "
        "met the annual amount rule. The rules select different records for review. "
        "C2 flagged 387,066 records based on delay at fiscal year-end, C3 flagged "
        "48,943 of the 1,291,156 with both progress measures, and C4 flagged 74,002. "
        "In 2023, median paid investment per inhabitant was MXN 840 in municipalities "
        "with very low deprivation and MXN 4,268 in those with very high deprivation. "
        "Across the years, the Spearman correlation of the municipal deprivation "
        "index with paid investment per inhabitant ranged from .39 to .57. Direct "
        "award accounted for 49.8% of works-contract records from 2023 to 2025 and "
        "23.7% of their reported amount."
    ),
    "The static map and queries": (
        "The extension publishes six SQL-result layers in a static map and query "
        "interface (Fig. 5; Hurtado Avilés, 2026). The national view loads 32 state "
        "point files. Municipal detail loads on demand and the interface preserves "
        "the chosen filters. The verification script reruns the source queries and "
        "compares the outputs. Records carry source names and SHA-256 hashes so a "
        "reader can identify the version from which a displayed field was drawn. Of "
        "the 253,346 georeferenced projects in 2024, 158,919 have agency-reported "
        "links listed in an annex, including 37,682 PDF and 45 image links. The "
        "map filters by status, flag and evidence and uses OpenStreetMap geocoding "
        "for search. The Esri comparison in Fig. 6 uses the last pre-project release and the "
        "latest available release. State outlines provide orientation. The filters "
        "use the nearest municipal seat and report omissions, as illustrated in Fig. 5."
    ),
    "This work presented a pragmatic architecture": (
        "RQ1 concerns historical traceability in the proposed deployment. The "
        "prototype uses a PostgreSQL star schema, an S3-compatible image store and "
        "a Flask API. In the self-hosted run with 1,247 synthetic works, the "
        "delayed-works view averaged 2 ms and the unpaginated portfolio endpoint "
        "averaged 566 ms (Section 7.2). The versioned dimensions establish the "
        "design for historical traceability (Section 4.2). Evaluating that design "
        "on Supabase and R2 and in routine municipal operations remains an open "
        "part of RQ1. For RQ2, the event fact table provides an audit trail, the "
        "work-month snapshots support progress and spending queries, and five "
        "dimensions retain Type 2 history. The resulting schema supports the delay, "
        "budget and participation analyses in the prototype. The event and snapshot "
        "facts support different readings of the same work. An auditor can inspect a "
        "sequence of recorded actions, while a portfolio query can compare the latest "
        "available cumulative amounts for a common period. These two tasks motivated "
        "the two fact grains. The evaluation describes their behaviour together and "
        "does not estimate the effect of replacing one dimension type or refresh "
        "strategy with another."
    ),
    "The proposal shows that it is possible": (
        "For RQ3, the revised rule improved mean precision from .462 to .511 and "
        "recall from .351 to .411 in the portfolios simulated at the 15% setting "
        "(Table 2). The official reports have no verified anomaly labels. In "
        "Naucalpan, for example, the progress and payment fields trigger review of "
        "a tank project, and the later imagery shows a structure at the site "
        "(Section 9.4). Establishing whether the published contract paid for that "
        "structure requires records from the responsible agency."
    ),
    "RQ4 is answered in Sections": (
        "For RQ4, the lakehouse added 1,537,019 project-year rows and preserved "
        "the tested row counts and checksums of all 34 original database tables. "
        "The seven query pairs matched after serialisation (Section 9.1). DuckDB "
        "over the gold Parquet files ran the national aggregations faster. PostgreSQL "
        "ran the single-state and single-municipality queries faster. The checks "
        "cover the published queries and their defined output precision. The "
        "interoperability test answers a separate question about source coverage. "
        "The State of Mexico records populate 15 of the 37 top-level OC4IDS fields "
        "(Section 8.3). Valid OC4IDS output can therefore still have material "
        "gaps for a reader who needs to follow a project's history. The relational "
        "and graph projections can expose the records represented in the source, "
        "while additional disclosure fields depend on what an agency actually "
        "publishes. This is a coverage finding for the selected state and input files."
    ),
    "(1) There is no hosted dynamic deployment": (
        "The public demonstrations use static data, and the runnable API needs its "
        "own deployment. The map endpoints read the operational schema while the "
        "analysis endpoints read warehouse views. The two can show different states. "
        "Staff routes rely on request headers and citizen tokens are signed without "
        "expiry. Both paths need stronger access controls before a deployment can "
        "handle non-public records. Report completeness and freshness depend on "
        "field supervisors. The simple voting scheme may underrepresent minority "
        "views. Neither consideration was tested with residents. The browser "
        "demonstration uses a frozen set of synthetic examples and cannot test "
        "whether an incoming progress report reaches all read paths with the "
        "same timing. Testing freshness would require coordinated observations "
        "of the operational write, warehouse update and displayed values. "
        "The conference benchmark uses a seeded warehouse because municipal data "
        "could not be published, and the detector is evaluated against simulated "
        "causes. The official data cover spending reported to SHCP for federally "
        "funded projects. Its definitive 2025 file contains 91,062 projects, "
        "compared with 253,494 in 2024. The reason for that difference remains "
        "unverified. Annual project counts require comparable reporting coverage. "
        "A comparison with the municipal census also needs consistent reporting "
        "periods and identification of the funding source. Individual discrepancies "
        "require confirmation by the reporting agencies. Flags derived from those "
        "records are intended for case selection. A reviewer may need contracts, "
        "completion records or other evidence before attributing a discrepancy "
        "to the execution of a work. Public imagery can help locate a candidate "
        "site while leaving such attribution unresolved. "
        "The lakehouse measurements used one workstation, default PostgreSQL settings "
        "and SeaweedFS. The clean-clone rebuild started with cached source files "
        "whose hashes were verified. The elapsed time covers the rebuild from "
        "those inputs. The analytical lake holds structured project records. "
        "Photographs remain in object storage and the benchmark does not measure "
        "their retrieval."
    ),
    "The extension implements the conference lakehouse": (
        "A managed deployment would let us measure the same workload on R2 and "
        "evaluate the workflow with municipal staff. A field study should record "
        "report-preparation time and information-request volume. Labelled records "
        "would support an independent evaluation of the alert rule. Other priorities "
        "include stronger authentication, registering the RDF namespace and extending "
        "the OC4IDS projection beyond the State of Mexico. Computer vision, "
        "completion forecasts and other voting schemes each need a separate evaluation. "
        "We propose surveying the same residents before and after selected works "
        "to measure reported changes in satisfaction, usefulness and accessibility. "
        "An LLM-based agent could code anonymised responses alongside official "
        "records and dated images. Independent human coding would provide a reference "
        "for measuring agreement and reviewing disagreements. The study protocol "
        "would document sampling and attrition. Simulated respondents could support "
        "questionnaire design and agent testing. The measurement of perceptions "
        "would be based on responses collected from residents. Analyses would "
        "report the number of paired responses and address missing follow-up "
        "before interpreting any change in reported perceptions."
    ),
}

LEAD_INS = {
    "fact_work_monthly has a grain": "fact_work_monthly",
    "Generator. Anomalies are now": "Generator.",
    "Where it fails.": "Recall by cause.",
    "Design. C1 compares log budget": "Design.",
    "Results. At 15% prevalence, R2": "Results.",
}


def replace_prose(paragraph, revised, lead_in):
    """Keep prose typography and any code identifiers reused in the revision."""
    runs = paragraph.runs
    body_properties = max(runs, key=lambda run: len(run.text))._r.rPr
    code_properties = {
        run.text: run._r.rPr for run in runs
        if run.font.name == "Courier New" and run.text.strip()
    }
    lead_properties = runs[0]._r.rPr
    for run in runs:
        paragraph._p.remove(run._r)

    def add_text(value, properties):
        if value:
            run = paragraph.add_run(value)
            if properties is not None:
                run._r.insert(0, deepcopy(properties))
            run.font.highlight_color = WD_COLOR_INDEX.YELLOW

    if lead_in:
        add_text(lead_in, lead_properties)
        revised = revised[len(lead_in):]
    if not code_properties:
        add_text(revised, body_properties)
        return
    identifiers = "|".join(map(re.escape, sorted(code_properties, key=len, reverse=True)))
    for value in re.split(rf"(?<![\w/])({identifiers})(?![\w/])", revised):
        add_text(value, code_properties.get(value, body_properties))


def replace_run_fragment(paragraph, before, after):
    """Edit one text run while retaining adjacent hyperlinks and native equations."""
    matches = [run for run in paragraph.runs if before in run.text]
    if len(matches) != 1:
        raise ValueError(f"Expected the passage in one text run: {before}")
    run = matches[0]
    run.text = run.text.replace(before, after, 1)
    run.font.highlight_color = WD_COLOR_INDEX.YELLOW


def revise(source):
    if sha256(source.read_bytes()).hexdigest() != SOURCE_HASH:
        raise ValueError("The manuscript differs from the v1 used for this revision.")
    doc = Document(source)
    for anchor, revised in REVISIONS.items():
        paragraph = find(doc, anchor)
        if any(child.tag not in {qn("w:pPr"), qn("w:r")} for child in paragraph._p):
            raise ValueError(f"Replacement would remove a Word field or object: {anchor}")
        replace_prose(paragraph, revised, LEAD_INS.get(anchor))

    abstract = doc.tables[0].cell(0, 0).paragraphs[0]
    replace_run_fragment(abstract, abstract.runs[1].text, ABSTRACT)
    rq2 = find(doc, "RQ2.")
    replace_run_fragment(
        rq2, rq2.runs[-1].text,
        "How do the fact-table grains, dimension versioning and view refresh strategy "
        "support delay monitoring, budget alerts and citizen participation in one warehouse?",
    )
    replace_run_fragment(
        find(doc, "The corresponding anomaly score"),
        ", so the rule evaluated in Section 7.4 is the rule an operator runs.",
        ". Section 7.4 evaluates the corresponding decision criteria on simulated "
        "bimonthly work-periods.",
    )
    replace_run_fragment(
        find(doc, "Fig. 2. Dimensional star schema"),
        "The monthly fact table is conformed only with the five SCD 2 dimensions and "
        "the time dimension.",
        "The monthly fact table links directly to the work and time dimensions.",
    )
    replace_run_fragment(
        find(doc, "These are standard SQL views"),
        "— the views execute in tens of milliseconds over the partitioned fact table, "
        "so materialisation would buy little while introducing a staleness window; and "
        "since alerts must be actionable the moment a supervisor uploads a report, a "
        "live view is semantically preferable, with no refresh job to schedule or to fail.",
        "— the current design computes each view from committed warehouse records "
        "at query time. The reference benchmark times selected live views (Section 7.2). "
        "A materialised view would need a refresh schedule, whose interval would determine "
        "when newly recorded rows could appear in that view.",
    )
    replace_run_fragment(
        find(doc, "The lakehouse code, queries"),
        "The reported measurements correspond to code commit 661e7da.",
        "Commit 661e7da identifies the updated implementation. The archived clean-clone "
        "benchmark used commit a302bb8 (lakehouse/verificacion/evidencia_clon_limpio.txt).",
    )
    replace_run_fragment(
        find(doc, "Declaration on the Use of Generative AI"),
        "Codex (OpenAI) assisted with language, consistency, website usability and "
        "manuscript revisions.",
        "Codex (OpenAI) assisted with language, consistency, website usability and "
        "manuscript revisions, including checking claims against the code and archived "
        "results and proposing changes to the text.",
    )

    # Fit the revised prose within the page limit using paragraph spacing only.
    # The template itself, font sizes, line spacing and page margins stay intact.
    paragraphs = doc.paragraphs
    start = next(i for i, p in enumerate(paragraphs) if p.text == "1 Introduction")
    references = next(i for i, p in enumerate(paragraphs) if p.text == "References")
    disclosure = next(i for i, p in enumerate(paragraphs)
                      if p.text.startswith("Declaration on the Use of Generative AI"))
    for paragraph in paragraphs[start:references]:
        if (paragraph.style.name == "Normal" and paragraph.text.strip()
                and paragraph.paragraph_format.space_after is None):
            paragraph.paragraph_format.space_after = Pt(1)
    for paragraph in paragraphs[references + 1:disclosure]:
        if paragraph.text.strip():
            paragraph.paragraph_format.space_after = Pt(0)
        elif len(paragraph._p) == 0:
            paragraph._p.getparent().remove(paragraph._p)

    # Keep both visual comparisons together, followed by the case interpretation.
    example = find(doc, "The example project is a drinking-water tank")
    find(doc, "Fig. 6. Esri captures")._p.addnext(example._p)
    return doc


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    if args.output.resolve() in {SOURCE.resolve(), (HERE / "Paper37_IJCOPI_v0_fiel.docx").resolve()}:
        parser.error("Choose a separate path for the revised manuscript.")
    revise(SOURCE).save(args.output)
    print(args.output)


if __name__ == "__main__":
    main()

