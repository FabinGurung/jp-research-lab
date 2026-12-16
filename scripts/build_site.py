#!/usr/bin/env python3
"""Deterministic static-site publication driver; navigation/renderer helpers are shared."""
from __future__ import annotations
import argparse, html, json, shutil
from pathlib import Path
from urllib.parse import quote
from site_core import ROOT, REPO_URL, SITE_URL, load, esc, branch_url, drive_url, evidence_html, shell, write
from site_pages import build_home, render_start_here, render_owner_prompt, render_owner_directory
from site_search import render_search
from site_document_engineering import build_document_pages
from site_family_portal import build_family_home, build_academic_portal
from site_fabin_experiment import build_fabin_experiment

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--out",default="dist"); args=ap.parse_args()
    out=ROOT/args.out
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True)
    researchers=load(Path("registry/researchers.json"))["researchers"]
    folder_roles=load(Path("registry/researcher-folder-roles.json"))
    owner_status=load(Path("registry/researcher-migration-status.json"))
    owner_by_id={x["researcher_id"]:x for x in owner_status["records"]}
    folder_by_slug={x["researcher_slug"]:x for x in folder_roles["records"]}
    websites=load(Path("registry/websites.json"))["websites"]
    branches=load(Path("registry/branch-registry.json"))
    policy=load(Path("controls/repository.control.json"))
    controls={
      "Discussion":load(Path("controls/discussion.control.json")),
      "LaTeX":load(Path("controls/latex/tower.json")),
      "Presentation":load(Path("controls/presentation.control.json")),
      "Website":load(Path("controls/website.control.json"))
    }
    debts=load(Path("registry/debts.json"))["debts"]
    manoj_audit=load(Path("registry/drive-audits/02-thesis/manoj-bhandari.json"))
    avishek_audit=load(Path("registry/drive-audits/02-thesis/avishek-kumar-mandal.json"))
    root_rescan=load(Path("registry/drive-audits/02-thesis/root-rescan-20261008.json"))
    batch_audits={
        slug:load(Path(f"registry/drive-audits/02-thesis/{slug}.json"))
        for slug in ("rural-road-maintenance","safal-dawadi","saugat-paneru","nabin-bista","krishna-kumar-gupta","shisheer-kc","sunil-rana","fabin-gurung","master-index")
    }
    (out/"assets").mkdir(); shutil.copy2(ROOT/"web/styles.css",out/"assets/styles.css"); shutil.copy2(ROOT/"web/theme.js",out/"assets/theme.js"); shutil.copy2(ROOT/"web/branches.js",out/"assets/branches.js"); shutil.copy2(ROOT/"web/motion.js",out/"assets/motion.js"); shutil.copy2(ROOT/"web/prompt-copy.js",out/"assets/prompt-copy.js"); shutil.copy2(ROOT/"web/search.js",out/"assets/search.js"); shutil.copy2(ROOT/"web/menu.js",out/"assets/menu.js")
    (out/".nojekyll").write_text("",encoding="utf-8")
    # Restore the original public-safe standalone demos into the ONE main Pages deployment.
    # Source blobs retain the archived Git IDs and are immutable until separately revised.
    legacy=ROOT/"web/legacy-site"
    for site_name in ("methodology-demo","hydropower-data-model","hydropower-data-schema","hydropower-data-tables","hydropower-data-graph","hydropower-nepal-map"):
        src=legacy/site_name
        if src.is_dir(): shutil.copytree(src,out/site_name,dirs_exist_ok=True)
    home=build_family_home(researchers,folder_roles)
    build_fabin_experiment(ROOT,out)
    render_start_here(out)
    roadmap=load(Path("registry/roadmap.json"))
    def stage_cards(items,kind):
        return "".join(
          '<article class="card"><span class="badge">'+esc(x.get("status",x.get("state","OPEN")))+'</span>'
          +'<h3>'+esc(x["title"])+'</h3>'
          +'<p>'+esc(x.get("detail",x.get("done_when","")))+'</p>'
          +(('<p class="muted">'+esc(x.get("priority",""))+'</p>') if kind=="next" else "")
          +'</article>' for x in items
        )
    delivered=stage_cards(roadmap["developed"],"done")
    pending=stage_cards(roadmap["next"],"next")
    holds="".join('<li><strong>'+esc(x["id"])+'</strong> — '+esc(x["state"])+': '+esc(x["reason"])+'</li>' for x in roadmap["holds"])
    counterpart=roadmap["governance"]["linked_a7_roadmap"]
    roadmap_body=(
      '<main class="wrap hero"><div class="eyebrow">R&D · canonical development history and delivery roadmap</div>'
      '<h1>What we built, and what comes next</h1>'
      '<p class="lead">Point-in-time audit: 18/18 Drive direct children, 11 researchers, 33 whole-repository Git work refs, two Fabin research modules and six historical static demo directories. A folder audit is not final thesis approval.</p>'
      '<p><a href="'+esc(counterpart)+'">Open the A7 global control-plane roadmap →</a></p>'
      '<section class="section"><h2>Delivered</h2><div class="grid">'+delivered+'</div></section>'
      '<section class="section"><h2>Prioritized next work</h2><div class="grid">'+pending+'</div></section>'
      '<section class="section"><h2>Holds and debts that must stay visible</h2><ul>'+holds+'</ul></section>'
      '<section class="section"><h2>Durable handover</h2><p><a href="https://github.com/FabinGurung/JP_Research-and-Development/blob/main/docs/HANDOVER_TO_A7_20261009.md">Cross-thread handover for A7 →</a></p>'
      '<p><a href="https://github.com/FabinGurung/JP_Research-and-Development/blob/main/registry/roadmap.json">Machine-readable roadmap source →</a></p></section></main>'
    )
    write(out,"roadmap/index.html",shell("R&D Roadmap",roadmap_body,1))
    # Every observed Git branch (including legacy, template, source and rollback refs).
    branch_inventory=load(Path("registry/branch-inventory.json"))
    branch_rows=branch_inventory["branches"]
    branch_groups=branch_inventory["counts"]
    category_options="".join(f'<option value="{esc(k)}">{esc(k.replace("-"," ").title())} ({v})</option>' for k,v in sorted(branch_groups.items()))
    branch_table_rows="".join(
        '<tr data-branch-row data-category="'+esc(b["category"])+'" data-search="'+esc(" ".join((b["name"],b["category"],b["purpose"],b.get("primary_source_path") or "",b["source_status"])).lower())+'">'
        +'<td><a href="'+esc(branch_url(b["name"]))+'"><strong>'+esc(b["name"])+'</strong></a></td>'
        +'<td><span class="branch-pill">'+esc(b["category"])+'</span></td>'
        +'<td class="branch-description">'+esc(b["purpose"])+'</td>'
        +'<td class="code">'+esc(b.get("primary_source_path") or "—")+'</td>'
        +'<td><a class="code" title="'+esc(b["commit_sha"])+'" href="'+esc(REPO_URL+"/commit/"+b["commit_sha"])+'">'+esc(b["commit_sha"][:10])+'</a></td></tr>'
        for b in branch_rows
    )
    branch_body=(
        '<main class="wrap hero"><div class="eyebrow">Whole-repository Git source · audited branch refs</div>'
        '<h1>Every branch. Every purpose.</h1>'
        '<p class="lead">All '+str(len(branch_rows))+' branches observed on '+esc(branch_inventory["observed_date"])+'. Search each full name, role, purpose, source path and exact commit. This is a provider snapshot; GitHub live refs must be reread before a change.</p>'
        '<div class="notice">The 33 researcher branches still point to shared template code, not individual admitted thesis sources. The new <code>resource/**/v001</code> branches contain the updated whole-repository codebase and scoped source manifests. Original archived references have not been rewritten.</div>'
        '<section class="section"><div class="branch-toolbar">'
        '<label>Find branch<input id="branch-search" type="search" placeholder="Search researcher, source, snapshot, commit…" autocomplete="off"></label>'
        '<label>Branch type<select id="branch-category"><option value="">All categories</option>'+category_options+'</select></label>'
        '<span class="branch-count" id="branch-visible" aria-live="polite">'+str(len(branch_rows))+' / '+str(len(branch_rows))+' branches</span>'
        '</div><div class="branch-table-wrap"><table class="branch-table"><thead><tr><th>Git branch</th><th>Type</th><th>Intended use and actual status</th><th>Source path</th><th>Observed SHA</th></tr></thead><tbody>'+branch_table_rows+'</tbody></table></div>'
        '<p><a href="https://github.com/FabinGurung/JP_Research-and-Development/blob/main/registry/branch-inventory.json">Open machine-readable complete branch inventory →</a> · '
        '<a href="https://github.com/FabinGurung/JP_Research-and-Development/blob/main/docs/BRANCH_VERSIONING_AND_INVENTORY.md">Open versioning and rollback rule →</a></p>'
        '</section></main>'
    )
    write(out,"branches/index.html",shell("Every Git Branch",branch_body+'<script defer src="../assets/branches.js"></script>',1))
    home=home.replace("</main>",'<section class="wrap section"><h2>Code, branches and version history</h2><p class="lead">Search '+str(len(branch_rows))+' audited branches, their intended use, code paths and immutable commit snapshots. The single website is built from <code>main</code>.</p><p><a href="branches/index.html">Browse all Git branches →</a></p></section></main>')
    write(out,"index.html",shell("Home",home,0))
    directory="".join(f'<article class="card"><h3>{esc(r["display_name"])}</h3><p><span class="badge">{esc(r["qa_status"])}</span></p><p>{esc(r.get("topic_title") or "Topic title: ON HOLD")}</p><a href="{esc(r["slug"])}/index.html">Open →</a></article>' for r in researchers)
    directory='<p><a href="../thesis-infrastructure/index.html">Explore normalized thesis folder roles and stable Drive IDs →</a></p>'+directory
    write(out,"researchers/index.html",shell("Researchers",f'<main class="wrap hero"><div class="eyebrow">Researcher index</div><h1>Researcher workspaces</h1><p class="lead">No topic/title is published until human QA verifies it.</p><div class="grid">{directory}</div></main>',1))
    for r in researchers:
        lane_html=""
        for key,label in [("discussion","Discussion"),("latex","LaTeX"),("presentation","Presentation")]:
            lane=r["lanes"][key]
            lane_html+=f'<article class="lane"><h3>{label}</h3><div class="code">{esc(lane["branch"])}</div><p class="muted">{esc(lane["content_policy"])}</p><a href="{branch_url(lane["branch"])}">Open Git branch →</a></article>'
        modules=[w for w in websites if w.get("researcher_id")==r["researcher_id"]]
        website_section=""
        if modules:
            module_cards=""
            for w in modules:
                wd=w.get("drive",{})
                extra=""
                if w.get("research_title"):
                    extra+=f'<p><strong>Research:</strong> {esc(w["research_title"])}</p>'
                if w.get("application_status"):
                    extra+=f'<p class="muted">Application: {esc(w["application_status"])}</p>'
                if w.get("research_status"):
                    extra+=f'<p class="muted">Research state: {esc(w["research_status"])}</p>'
                if wd.get("current_manuscript_pdf_id"):
                    extra+=f'<p><a href="{drive_url(wd["current_manuscript_pdf_id"])}">Open current manuscript PDF →</a></p>'
                if wd.get("submitted_form_e_pdf_id"):
                    extra+=f'<p><a href="{drive_url(wd["submitted_form_e_pdf_id"])}">Open submitted Form E →</a></p>'
                if w.get("public_site_path"):
                    live=SITE_URL.rstrip("/")+w["public_site_path"]
                    extra+='<p><a href="'+esc(live)+'">Open published website →</a></p>'
                module_cards+='<article class="lane"><h3>'+esc(w["label"])+'</h3><div class="code">Researcher module · '+esc(w["state"])+'</div>'+extra+'<a href="'+branch_url(w["branch"])+'">Legacy branch (full repo snapshot) →</a></article>'
            if r["slug"] == "fabin-gurung":
                module_cards+=('<article class="lane"><h3>Four-workflow experiment</h3>'
                               '<p>A shared parameter model connects architectural drawings, structural calculations, scheduling and quantities.</p>'
                               '<p><a href="experiments/four-workflows/index.html">Open published website →</a></p>'
                               '<p><a href="https://docs.google.com/spreadsheets/d/159bayOLahr7Ueg9_5HIf1rZy-0QYB91joQ_sVZXcdq0/edit">Master inputs →</a> · '
                               '<a href="https://docs.google.com/document/d/14F2yGpl_Sd5oIo7cfANM7JoZJEeL44chaJSK4RiyVtY/edit">Academic narrative →</a></p></article>')
            website_section='<section class="section"><h2>Existing website modules</h2><div class="lanes">'+module_cards+'</div></section>'
        researcher_debts=[d for d in debts if d.get("researcher_id")==r["researcher_id"] and d.get("status") in ("OPEN","HOLD")]
        debt_section=""
        if researcher_debts:
            debt_section=f'<section class="section"><h2>Research debt</h2><div class="notice">{len(researcher_debts)} governed open/held item(s). <a href="debts/index.html">Open debt subpage →</a></div></section>'
        status_label="TITLE VERIFIED · OTHER POINTERS HOLD" if r["qa_status"]=="TITLE_VERIFIED_OTHER_POINTERS_HOLD" else "HOLD · HUMAN QA REQUIRED"
        title_value=r.get("topic_title") or "ON HOLD"
        notice_text=r.get("public_note") or ("Title verified by user; remaining Drive pointers stay on hold pending lane-specific QA." if r["qa_status"]=="TITLE_VERIFIED_OTHER_POINTERS_HOLD" else "Research topic, title, short page name and all Drive file IDs are intentionally unpublished until human QA.")
        drive=r["drive"]
        rows=[
          ("Discussion Google Doc",drive.get("discussion_google_doc_id")),
          ("Research project Drive folder",drive.get("project_root_drive_id")),
          ("CKPT15 current working PDF" if r["slug"]=="shisheer-kc" else "Working thesis PDF",drive.get("working_pdf_drive_id")),
          ("Editable modular LaTeX folder",drive.get("latex_working_folder_drive_id")),
          ("LaTeX main.tex",drive.get("latex_working_entrypoint_drive_id")),
          ("LaTeX source",drive.get("latex_source_drive_id")),
          ("LaTeX source package",drive.get("latex_source_package_drive_id")),
          ("CKPT15 cumulative review PDF (pre-template rebuild)" if drive.get("latex_working_folder_drive_id") else "Formatting-only preview PDF (NON-PRODUCTION)",drive.get("preview_pdf_drive_id")),
          ("Formatting preview source ZIP",drive.get("preview_latex_source_package_drive_id")),
          ("Researcher review matrix",drive.get("discussion_review_matrix_drive_id")),
          ("Presentation PDF",drive.get("presentation_pdf_drive_id")),
          ("Presentation PPTX",drive.get("presentation_pptx_drive_id")),
          ("Word review derivative",drive.get("word_review_derivative_drive_id")),
          ("Working thesis DOCX",drive.get("working_thesis_docx_drive_id")),
          ("Unpromoted candidate DOCX",drive.get("candidate_source_docx_drive_id")),
          ("Scientific audit PDF",drive.get("science_audit_pdf_drive_id")),
          ("Researcher action PDF",drive.get("researcher_action_pdf_drive_id")),
          ("Discussion READ FIRST",drive.get("discussion_read_first_drive_id")),
          ("Live thesis Google Doc",drive.get("thesis_google_doc_id")),
          ("Live presentation Google Slides",drive.get("presentation_google_slides_drive_id")),
        ]
        # A migrated, browsable working folder is the public-facing source path.
        # Keep historical ZIP IDs in the registry for provenance, but not as a
        # competing primary website link once that folder is populated.
        if drive.get("latex_working_folder_drive_id"):
            rows = [(label, fid) for (label, fid) in rows if label not in (
                "LaTeX source package", "Formatting preview source ZIP")]
        if r["slug"] == "shisheer-kc":
            rows = [(label, fid) for label, fid in rows if label not in ("LaTeX source package", "Formatting preview source ZIP")]
            if drive.get("latest_supplied_presentation_layout_pptx_drive_id"):
                rows = [("Earlier presentation PDF (historical)", fid) if label == "Presentation PDF" else ("Earlier presentation PPTX (historical)", fid) if label == "Presentation PPTX" else (label, fid) for label, fid in rows]
                rows.insert(0, ("Latest supplied presentation PPTX — methodology layout revised 6 Dec 2026 (formatting only)", drive["latest_supplied_presentation_layout_pptx_drive_id"]))
        # Optional verified CURRENT links are additive; historical Drive rows remain intact.
        if drive.get("current_compiled_pdf_drive_id"):
            rows.insert(2, ("Latest CURRENT thesis PDF", drive["current_compiled_pdf_drive_id"]))
        if drive.get("current_latex_source_archive_drive_id"):
            rows.insert(3, ("Latest corrected LaTeX source ZIP (Drive)", drive["current_latex_source_archive_drive_id"]))
        if drive.get("qa_build02_pdf_drive_id"):
            rows.append(("Technical QA PDF — SEQ049 Build02 (NOT CURRENT)", drive["qa_build02_pdf_drive_id"]))
        if drive.get("qa_build02_source_zip_drive_id"):
            rows.append(("Technical QA source ZIP — Build02 (NOT NEW SCIENCE)", drive["qa_build02_source_zip_drive_id"]))
        if drive.get("seq052_full_compiled_pdf_drive_id"):
            rows.insert(0, ("NEWEST thesis PDF — LATEX_SEQ052 (95 pages, source-reported)", drive["seq052_full_compiled_pdf_drive_id"]))
        if drive.get("seq052_complete_latex_zip_drive_id"):
            rows.insert(1, ("LATEX_SEQ052 complete reproducible source ZIP", drive["seq052_complete_latex_zip_drive_id"]))
        if drive.get("seq053_full_compiled_pdf_drive_id"):
            rows.insert(0, ("NEWEST separately compiled thesis — LATEX_SEQ053 (69 pages)", drive["seq053_full_compiled_pdf_drive_id"]))
        if drive.get("seq053_complete_latex_zip_drive_id"):
            rows.insert(1, ("LATEX_SEQ053 complete LaTeX source ZIP", drive["seq053_complete_latex_zip_drive_id"]))
        if drive.get("seq054_full_compiled_pdf_drive_id"):
            rows.insert(0, ("NEWEST thesis PDF — LATEX_SEQ054 (77 pages, nine Chapter 4 sections)", drive["seq054_full_compiled_pdf_drive_id"]))
        if drive.get("seq054_complete_latex_zip_drive_id"):
            rows.insert(1, ("LATEX_SEQ054 full reproducible LaTeX and source-data ZIP", drive["seq054_complete_latex_zip_drive_id"]))
        if drive.get("seq055_full_compiled_pdf_drive_id"):
            rows.insert(0, ("NEWEST thesis PDF — LATEX_SEQ055 (81 pages, 14 added results graphs)", drive["seq055_full_compiled_pdf_drive_id"]))
        if drive.get("seq055_complete_latex_zip_drive_id"):
            rows.insert(1, ("LATEX_SEQ055 complete reproducible LaTeX ZIP", drive["seq055_complete_latex_zip_drive_id"]))
        if drive.get("seq056_full_compiled_pdf_drive_id"):
            rows.insert(0, ("NEWEST thesis PDF — LATEX_SEQ056 (Table 4.6 correction)", drive["seq056_full_compiled_pdf_drive_id"]))
        if drive.get("seq056_complete_latex_zip_drive_id"):
            rows.insert(1, ("LATEX_SEQ056 complete LaTeX source ZIP", drive["seq056_complete_latex_zip_drive_id"]))
        if r["slug"] == "nabin-bista":
            # Only the owning CURRENT is authoritative; older admitted links remain historical.
            rows = [(label.replace("NEWEST", "Historical").replace("Working thesis PDF", "Earlier working thesis PDF").replace("LaTeX source package", "Earlier LaTeX source package") if label.startswith("NEWEST") or label in ("Working thesis PDF", "LaTeX source package") else label, fid) for label, fid in rows]
            rows = [("LATEX_SEQ087 CURRENT thesis PDF (106 pages)" if label == "Latest CURRENT thesis PDF" else "LATEX_SEQ087 CURRENT complete LaTeX ZIP" if label == "Latest corrected LaTeX source ZIP (Drive)" else label, fid) for label, fid in rows]
            rows.extend([("Historical SEQ049 compiled PDF", drive.get("historical_seq049_compiled_pdf_drive_id")), ("Historical SEQ049 source ZIP", drive.get("historical_seq049_latex_source_archive_drive_id"))])
        def _researcher_drive_link(label, file_id):
            if not file_id:
                return '<span class="badge">ON HOLD</span>'
            if label == "Editable modular LaTeX folder":
                return '<a href="https://drive.google.com/drive/folders/' + esc(file_id) + '">Browse source folder</a>'
            return '<a href="' + esc(drive_url(file_id)) + '">Open Drive file</a>'
        links="".join(f'<div>{esc(label)}</div><div>{_researcher_drive_link(label, fid)}</div>' for label, fid in rows)
        body=f'''<main class="wrap hero"><div class="eyebrow">{esc(r["researcher_id"])}</div><h1>{esc(r["display_name"])}</h1><p><span class="badge">{esc(status_label)}</span></p><div class="notice">{esc(notice_text)}</div><section class="section"><h2>Topic</h2><div class="kvs"><div>Title</div><div>{esc(title_value)}</div><div>Short name</div><div>{esc(r.get("topic_short_name") or "ON HOLD")}</div></div></section><section class="section"><h2>Version control and source</h2><p>Git branches are full-repository commits; these researcher-named refs are compatibility/work lanes. Public-safe website and tool code is versioned in the common <a href="https://github.com/FabinGurung/jp-research-lab/tree/main">GitHub main repository</a>. Original thesis source packages and compiled outputs remain in Google Drive until an explicit source-code admission/migration is approved.</p></section><section class="section"><h2>Research lanes</h2><div class="lanes">{lane_html}</div></section>{website_section}{debt_section}<section class="section"><h2>Google Drive outputs</h2><div class="kvs">{links}</div></section></main>'''
        # Shisheer CURRENT remains a permanent open modular Drive source, no new ZIP.
        if r["slug"] == "shisheer-kc" and drive.get("latex_working_folder_drive_id"):
            current_pdf = drive_url(drive["working_pdf_drive_id"])
            live_source = "https://drive.google.com/drive/folders/" + drive["latex_working_folder_drive_id"]
            main_tex = drive_url(drive["latex_working_entrypoint_drive_id"])
            front_tex = drive_url(drive["current_frontmatter_entrypoint_drive_id"])
            chapter3_tex = drive_url(drive["current_chapter3_entrypoint_drive_id"])
            end_tex = drive_url(drive["current_endmatter_entrypoint_drive_id"])
            supplement_tex = drive_url(drive["current_open_scoped_hydraulics_appendix_tex_drive_id"])
            monthly_figure = drive_url(drive["current_monthly_reconstructed_downstream_figure_drive_id"])
            corrections_doc = "https://docs.google.com/document/d/" + drive["corrections_live_google_doc_id"] + "/edit"
            handover_base = REPO_URL + "/blob/main/docs/handovers/"
            current_section = (
                '<section class="section"><h2>CURRENT thesis and open LaTeX — 18 November 2026</h2>'
                '<div class="notice"><strong>CURRENT working manuscript: 62 A4 pages.</strong> '
                'Version 000004 replaces the previous 58-page release at the same permanent Drive ID. '
                'November 2026 title pages, original 3x university logo scale, separate appendix list, '
                'and embedded Times New Roman; original PRE/POST versions retained.</div>'
                '<p><a href="' + esc(current_pdf) + '">000004-CURRENT-001 — CURRENT thesis PDF (62 pages)</a> · '
                '<a href="' + esc(live_source) + '">Browse CURRENT open modular LaTeX files</a></p>'
                '<p><a href="' + esc(main_tex) + '">000004-CURRENT-002 — main.tex</a> · '
                '<a href="' + esc(front_tex) + '">000004-CURRENT-013 — frontmatter.tex</a> · '
                '<a href="' + esc(chapter3_tex) + '">000004-CURRENT-019 — chapter3.tex</a> · '
                '<a href="' + esc(end_tex) + '">000004-CURRENT-057 — endmatter.tex</a> · '
                '<a href="' + esc(supplement_tex) + '">000004-CURRENT-059 — supplementary model appendix</a></p>'
                '<p><a href="' + esc(monthly_figure) + '">Reconstructed monthly downstream-flow figure</a> · '
                '<a href="' + esc(corrections_doc) + '">Open complete 000004 CURRENT file register (109 live files, 17 folders), checklist and owner reminders</a> · '
                '<a href="https://fabingurung.github.io/JP_A7_System_Registry_and_Knowledge_Graph/memory-wall.html#live-file-version-control">A7 Memory Wall · live-ID version policy</a></p>'
                '<p class="muted">35-item checklist: 31 done; 4 partial, documented in the live Google Doc. '
                'Archived hydraulic-model comparisons do not establish an approved minimum release. '
                'The shared university LaTeX template remains unchanged. No new ZIP was created.</p>'
                '<p><a href="' + esc(handover_base + "BINAY_KARKI_RSH006_ENGINE_AND_OPEN_LATEX_20261118.md") + '">Binay Karki handover</a> · '
                '<a href="' + esc(handover_base + "ALL_RESEARCHERS_LATEST_ENGINE_AND_VERSION_PATH_20261118.md") + '">All-researcher engine handover</a></p>'
                '</section>'
            )
            body = body.replace("</main>", current_section + "</main>")
        # Scoped Git source link appears only when explicitly registered for a researcher.
        if r.get("git_source_manifest_path"):
            source_path = r["git_source_manifest_path"]
            source_state = r.get("git_source_status", "Source imported; independent PDF QA pending")
            git_source_url = REPO_URL + "/blob/main/" + source_path
            body = body.replace("</main>", '<section class="section"><h2>Versioned thesis source</h2><p><a href="' + esc(git_source_url) + '">Open Nabin thesis source manifest in GitHub →</a></p><p class="muted">' + esc(source_state) + '</p></section></main>')
        if r["slug"] == "nabin-bista":
            current = load(Path("researchers/nabin-bista/latex/versions/CURRENT.json"))
            milestone = current.get("milestone", {})
            if milestone:
                tag_status = esc(milestone.get("state", "UNVERIFIED"))
                target_url = REPO_URL + "/commit/" + milestone["target_commit"]
                release_link = ('<p><a href="' + esc(milestone["release_url"]) + '">Verified annotated milestone Release →</a></p>') if milestone.get("release_url") else ""
                body = body.replace("</main>", '<section class="section"><h2>Black-book thesis milestone</h2><p><strong>' + esc(current["latex_current_working_release"]) + '</strong> — ' + esc(str(current["pages"])) + ' pages. ' + tag_status + '.</p><p><a href="' + esc(target_url) + '">Exact historical closeout commit →</a></p>' + release_link + '<p>Technical working-thesis release; scholarly approval and journal manuscript are separate.</p></section></main>')
        if r.get("next_handoff_prompt_path"):
            handoff_url = REPO_URL + "/blob/main/" + r["next_handoff_prompt_path"]
            issue_numbers = r.get("open_task_issue_numbers", [])
            issue_list = "".join('<li><a href="' + esc(REPO_URL + "/issues/" + str(v)) + '">Task #' + esc(str(v)) + '</a></li>' for v in issue_numbers)
            handoff_notice = "Historical intake plan; the owning CURRENT above supersedes its old thesis baseline. Scientific and institutional approval remain separate." if r["slug"] == "nabin-bista" else "Intake material is not yet an approved thesis release. See tracked scientific and figure-completeness tasks before proposing a new PDF."
            body = body.replace("</main>", '<section class="section"><h2>Researcher release handoff and pending tasks</h2><p><a href="' + esc(handoff_url) + '">Read complete LaTeX source-to-PDF inclusion plan</a></p><p>' + esc(handoff_notice) + '</p><ul>' + issue_list + '</ul></section></main>')
        if drive.get("project_root_drive_id"):
            folder_url="https://drive.google.com/drive/folders/"+drive["project_root_drive_id"]
            body=body.replace("</main>",'<section class="section"><h2>Canonical project folder</h2><p><a href="'+esc(folder_url)+'">Open complete Google Drive project cabinet →</a></p><p>GitHub contains public-safe source and pointers; the Drive folder contains original/compiled researcher documents subject to Drive permissions.</p></section></main>')
        latest=r.get("latest_review")
        if latest:
            source_ref=REPO_URL+"/tree/"+latest["branch"]+"/"+latest["manuscript_path"]
            pdf_ref=drive_url(latest.get("pdf_drive_id"))
            review_box='<section class="section"><h2>Current versioned LaTeX manuscript</h2><div class="notice"><strong>'+esc(latest["version"])+' — technical review only.</strong> '+esc(latest["status"])+'</div><p><a href="'+esc(source_ref)+'">Open latest GitHub LaTeX branch →</a></p>'
            if pdf_ref:
                review_box+='<p><a href="'+esc(pdf_ref)+'">Open current review PDF in Google Drive →</a></p>'
            review_box+='<p class="muted">Previous Git branches remain available as immutable fallbacks. This link does not imply supervisor approval.</p></section>'
            body=body.replace("</main>",review_box+"</main>")
        # Shared central LaTeX links: visible on EVERY registered researcher page.
        shared=('<section class="section"><h2>Shared LaTeX, semantics and validation</h2>'
                '<p>One canonical PU template, academic authorial-integrity policy and '
                'source/PDF QA system for all researchers; no cross-researcher science.</p>'
                '<p><a href="../../controls/latex/index.html">Open single LaTeX control tower →</a> · '
                '<a href="../../controls/latex/semantics/index.html">Semantic rules and checker →</a></p>'
                '<p><a href="https://docs.google.com/document/d/1WS5L8UjDxumtcsx2sSAb7cdQor8ryTK5_ukkvUfWp2k/edit">Shared LaTeX build guide →</a> · '
                '<a href="https://docs.google.com/document/d/1tX7hBF1DN-8llL2dBA-C08Ig5hs2npnRvS38X9qQSqY/edit">Font resource manifest (authorized access) →</a> · '
                '<a href="../../memory-wall/index.html">Academic writing guardrail →</a></p></section>')
        body=body.replace("</main>",shared+"</main>")
        if r["slug"]=="safal-dawadi":
            body=body.replace("</main>",'<section class="section"><h2>LaTeX preparation control</h2><div class="notice">Researcher source, PDF and A9 states are independently versioned. Read live project controls and recent releases before claiming scientific, university-format or A9 Main approval.</div><p><a href="../../controls/latex/safal-dawadi/index.html">Open Safal project LaTeX status →</a></p></section></main>')
        # Folder-role aliases come from the provider-read registry, not inferred names.
        mapped=folder_by_slug[r["slug"]]
        present=[x for x in mapped["roles"] if x["existing_drive_folder_id"]]
        absent=[x for x in mapped["roles"] if not x["existing_drive_folder_id"]]
        role_items="".join(
            '<div>'+esc(x["logical_role"])+'</div><div><a href="'+esc("https://drive.google.com/drive/folders/"+x["existing_drive_folder_id"])+'">'+esc(x["current_name"])+'</a> · '+esc(x["status"])+'</div>'
            for x in present
        )
        unmapped="".join('<li>'+esc(x["logical_role"])+' — '+esc(x["status"])+'</li>' for x in absent)
        handover=REPO_URL+"/blob/main/docs/researcher-normalization/"+r["researcher_id"]+"__folder_handover.md"
        folder_section='<section class="section"><h2>Drive folder roles (ID-preserving)</h2>'
        folder_section+='<p>Role aliases are read-only, project ID is not asserted, and unchanged folders are REUSED. Local/Main acknowledgments are never inferred.</p>'
        folder_section+='<div class="kvs">'+role_items+'</div>'
        folder_section+='<details><summary>Unverified direct-child roles ('+str(len(absent))+')</summary><ul>'+unmapped+'</ul></details>'
        folder_section+='<p><a href="'+esc(handover)+'">Open owner-thread folder normalization handover →</a> · <a href="../../thesis-infrastructure/index.html">All researcher folder roles →</a></p></section>'
        body=body.replace("</main>",folder_section+"</main>")
        owner_prompt=REPO_URL+"/blob/main/prompts/researchers/"+r["researcher_id"]+"__"+r["slug"]+".md"
        owner_state=owner_by_id[r["researcher_id"]]["state"]
        owner_section='<section class="section"><h2>Opt-in workspace modernization</h2><p><strong>Execution state:</strong> '+esc(owner_state)+'</p>'
        owner_section+='<p>No folder changes occur unless the user pastes this exact owner-specific prompt in this researcher chat. Deletion is forbidden; safe reuse and evidence-backed archiving are preferred.</p>'
        owner_section+='<p><a href="'+esc("../../owner-prompts/"+r["slug"]+"/index.html")+'">Copy complete handover here →</a> · <a href="'+esc(owner_prompt)+'">Verify Git source →</a></p></section>'
        body=body.replace("</main>",owner_section+"</main>")
        render_owner_prompt(out,r,owner_by_id)
        write(out,f'researchers/{r["slug"]}/index.html',shell(r["display_name"],body,2))
        if researcher_debts:
            debt_cards=""
            for d in researcher_debts:
                evidence=evidence_html(d)
                debt_cards+=f'<article class="card"><span class="badge">{esc(d["status"])}</span><h3>{esc(d["title"])}</h3><p>{esc(d["description"])}</p><p><strong>Category:</strong> {esc(d["category"])} · <strong>Severity:</strong> {esc(d["severity"])}</p><ul>{evidence}</ul><p><strong>Close when:</strong> {esc(d["close_when"])}</p></article>'
            debt_body=f'<main class="wrap hero"><div class="eyebrow">{esc(r["researcher_id"])} · governed debt</div><h1>{esc(r["display_name"])} — Research Debts</h1><p class="lead">Only verified open/held debt is listed here. Closing an item requires provider-read evidence and an updated registry state.</p><div class="grid">{debt_cards}</div><p><a href="../index.html">← Back to researcher workspace</a></p></main>'
            write(out,f'researchers/{r["slug"]}/debts/index.html',shell(f'{r["display_name"]} Debts',debt_body,3))
    render_owner_directory(out,researchers,owner_by_id)
    folder_summary=[]
    for rr in folder_roles["records"]:
        root_id=rr.get("existing_project_root_drive_id")
        root_link='<a href="'+esc("https://drive.google.com/drive/folders/"+root_id)+'">Verified project root</a>' if root_id else '<strong>HOLD — root unknown</strong>'
        present=[x for x in rr["roles"] if x["existing_drive_folder_id"]]
        missing=[x for x in rr["roles"] if not x["existing_drive_folder_id"]]
        short=""
        for it in present:
            short+='<li><code>'+esc(it["logical_role"])+'</code> → <a href="'+esc("https://drive.google.com/drive/folders/"+it["existing_drive_folder_id"])+'">'+esc(it["current_name"])+'</a> · '+esc(it["status"])+'</li>'
        extras="".join('<li>'+esc(x["logical_role"])+": "+esc(x["current_name"])+'</li>' for x in rr["researcher_specific_extensions"])
        handover_link=REPO_URL+"/blob/main/docs/researcher-normalization/"+rr["researcher_id"]+"__folder_handover.md"
        prompt_link=REPO_URL+"/blob/main/prompts/researchers/"+rr["researcher_id"]+"__"+rr["researcher_slug"]+".md"
        migration_state=owner_by_id[rr["researcher_id"]]["state"]
        folder_summary.append('<article class="card"><h3>'+esc(rr["researcher_id"]+" · "+rr["researcher_slug"])+'</h3>'
            +'<p>'+root_link+' · '+str(len(present))+' roles mapped · '+str(len(missing))+' roles unverified as direct child</p>'
            +'<p><strong>Owner migration:</strong> '+esc(migration_state)+' · <strong>A9:</strong> '+esc(rr["a9_main_sync_status"])+'</p>'
            +'<details><summary>Show mapped folders and specialized paths</summary><ul>'+short+extras+'</ul></details>'
            +'<p><a href="'+esc("../owner-prompts/"+rr["researcher_slug"]+"/index.html")+'">Copy full owner prompt →</a> · <a href="'+esc(prompt_link)+'">Git source →</a> · <a href="'+esc(handover_link)+'">Folder audit →</a> · <a href="'+esc("../researchers/"+rr["researcher_slug"]+"/index.html")+'">Workspace →</a></p></article>')
    thesis_body='<main class="wrap hero"><div class="eyebrow">R&D · one thesis infrastructure</div><h1>Researcher Drive roles and document automation</h1>'
    thesis_body+='<p class="lead">Eleven registered researchers, ten verified project roots. Drive IDs are stable identity; folder aliases are human names. Reuse is preferred. Nothing here is a bulk folder move or scientific approval.</p>'
    thesis_body+='<div class="flow"><div class="node">A7 researcher ID</div><div class="arrow">→</div><div class="node">Drive folder ID</div><div class="arrow">→</div><div class="node">R&D shared code + one LaTeX tower</div><div class="arrow">→</div><div class="node">Owning project and A9 Local/Main</div></div>'
    thesis_body+='<section class="section"><h2>Governed reuse</h2><p>Drive: scientific sources, Google Docs, DOCX, Google Slides, Colab, artifacts and PDFs. Git: shared scripts, admitted manuscript sources, configuration, version history and QA metadata. The owner thread handles authorized physical changes only after A9 PRE/POST and readback.</p>'
    thesis_body+='<p><a href="'+esc(REPO_URL+"/blob/main/registry/researcher-folder-roles.json")+'">Folder role registry JSON →</a> · <a href="'+esc(REPO_URL+"/blob/main/controls/researcher-folder-contract.json")+'">Folder contract →</a> · <a href="'+esc(REPO_URL+"/blob/main/docs/THESIS_FOLDER_NORMALIZATION_GAP_MATRIX_20261009.md")+'">Gap matrix →</a></p></section>'
    thesis_body+='<section class="section"><h2>Researcher-chat activation</h2><p>Choose exactly one named prompt below and paste it into that researcher’s owning chat. The migration status is PENDING until that owner supplies verified provider PRE/POST evidence. Central GitHub does not move Drive data.</p><p><a href="'+esc(REPO_URL+"/tree/main/prompts/researchers")+'">Open all eleven individual owner prompts →</a> · <a href="'+esc(REPO_URL+"/blob/main/controls/researcher-migration-rules.json")+'">Read zero-delete governance →</a></p></section>'
    thesis_body+='<section class="section"><h2>Researcher workspace directory</h2><div class="grid">'+''.join(folder_summary)+'</div></section>'
    thesis_body+='<section class="section"><h2>Shared automation status</h2><p>PU v1.13 source inventory: 144/144 rule identifiers. Generic build profiles: 11/11. Source preflight and PDF technical inspector are available; full PU 144-rule rendered production compliance remains OPEN. GitHub source gates are not scientific PDF build gates.</p>'
    thesis_body+='<p><a href="'+esc(REPO_URL+"/blob/main/registry/latex-build-profiles.json")+'">Build profiles →</a> · <a href="'+esc(REPO_URL+"/blob/main/controls/latex/pu-rule-enforcement-matrix.json")+'">144-rule enforcement roadmap →</a> · <a href="' + esc(REPO_URL+"/blob/main/docs/UNIVERSAL_THESIS_BUILD_READ_FIRST_20261009.md") + '">Linux build procedure →</a> · <a href="../controls/latex/index.html">Single LaTeX tower →</a></p></section></main>'
    write(out,"thesis-infrastructure/index.html",shell("Thesis Infrastructure",thesis_body,1))
    # Unified R&D main codebase: Fabin research subpages are deployed together.
    sitebase=SITE_URL.rstrip("/")
    fabin=next(r for r in researchers if r["slug"]=="fabin-gurung")
    fdrive=fabin["drive"]
    aec_research=[
        ("Current MSc Structural thesis working PDF",drive_url(fdrive.get("working_pdf_drive_id"))),
        ("Current editable LaTeX source ZIP",drive_url(fdrive.get("latex_source_package_drive_id"))),
        ("Midterm presentation PPTX",drive_url(fdrive.get("presentation_pptx_drive_id"))),
        ("Midterm presentation QA PDF",drive_url(fdrive.get("presentation_pdf_drive_id"))),
        ("Canonical Drive project cabinet","https://drive.google.com/drive/folders/"+fdrive["project_root_drive_id"]),
        ("Static AEC methodology demo",sitebase+"/methodology-demo/"),
        ("Four-workflow experiment",sitebase+"/researchers/fabin-gurung/experiments/four-workflows/"),
        ("JP Structural Analysis engine","https://fabingurung.github.io/jp-structural-analysis/"),
        ("Current GitHub source repository","https://github.com/FabinGurung/jp-research-lab/tree/main")
    ]
    def cards_for(links):
        return "".join('<article class="card"><h3>'+esc(label)+'</h3><a href="'+esc(url)+'">Open →</a></article>' for label,url in links if url)
    aec_body='<main class="wrap hero"><div class="eyebrow">Fabin Gurung / Paper 01 · MSc Structural Engineering</div><h1>'+esc(fabin["topic_title"])+'</h1><p class="lead">The AEC research website and original interactive methodology demo are now accessible within the unified JP R&D Pages build. The current MSc Structural Engineering manuscript is v0.21, a 79-page working thesis with a supplementary SAP2000 model-definition comparison. Numerical commercial-software verification is pending. Academic approval and final submission remain separate.</p><div class="grid">'+cards_for(aec_research)+'</div><section class="section"><h2>Code and provenance</h2><p>Live portal code is on repository <strong>main</strong>. Restored standalone demos are under <code>web/legacy-site/methodology-demo</code>, retaining the archived public-source blob identities. Git branches are whole-repository snapshots, not one-researcher file stores. Original research documents remain in Drive.</p><p><a href="../../index.html">← Fabin researcher workspace</a></p></section></main>'
    write(out,"researchers/fabin-gurung/websites/aec/index.html",shell("Fabin AEC Research",aec_body,4))
    hydro=next(w for w in websites if w.get("module_slug")=="hydropower-phd")
    hd=hydro.get("drive",{})
    proposal=hydro["proposal_defense_source"]
    hydro_links=[
        ("Current post-defense manuscript PDF (non-final)",drive_url(hd.get("current_manuscript_pdf_id"))),
        ("Current LaTeX manuscript source ZIP",drive_url(hd.get("current_manuscript_source_zip_id"))),
        ("Submitted PhD Form E PDF",drive_url(hd.get("submitted_form_e_pdf_id"))),
        ("PhD application cabinet","https://drive.google.com/drive/folders/"+hd["phd_application_root_id"]),
        ("Post-defense working research folder","https://drive.google.com/drive/folders/"+hd["post_defense_revision_root_id"]),
        ("Proposal defense viewer",sitebase+"/researchers/fabin-gurung/websites/hydropower-phd/proposal-defense/"),
        ("Nepal hydropower research map · archived demo",sitebase+"/hydropower-nepal-map/"),
        ("Relational model · schema view",sitebase+"/hydropower-data-schema/"),
        ("Relational model · table designer",sitebase+"/hydropower-data-tables/"),
        ("Relational model · interactive graph",sitebase+"/hydropower-data-graph/"),
        ("GitHub research site source","https://github.com/FabinGurung/jp-research-lab/tree/main")
    ]
    hydro_body='<main class="wrap hero"><div class="eyebrow">Fabin Gurung / Paper 02 · Hydropower PhD research</div><h1>'+esc(hydro["research_title"])+'</h1><p class="lead">Post-defense research framework: BIM/GIS, hydropower assets and normalized relationships for traceable infrastructure planning. Current manuscript v0.2 is QA-pass review, NOT a final PhD submission. Historical static visualizations are restored as research demos; they are not new verified site-suitability evidence.</p><div class="grid">'+cards_for(hydro_links)+'</div><section class="section"><h2>Scientific boundaries</h2><p>M1–M3 are not a final all-module scientific freeze, M4 remains unselected and M5 acceptance cutoffs remain open. Prototype GIS research and hydropower research-model demos do not replace formal feasibility, surveys or licensed engineering analysis.</p><p><a href="../../index.html">← Fabin researcher workspace</a></p></section></main>'
    write(out,"researchers/fabin-gurung/websites/hydropower-phd/index.html",shell("Fabin Hydropower PhD",hydro_body,4))
    defense_pdf=drive_url(proposal["pdf_seq16_drive_id"])
    defense_pptx=drive_url(proposal["pptx_seq16_drive_id"])
    defense_body='<main class="wrap hero"><div class="eyebrow">Fabin Gurung · PhD proposal defense · governed Drive output</div><h1>Hydropower research proposal defense</h1><p class="lead">Published GitHub page, provider-hosted PDF. This SEQ16 file is a historical proposal-defense output and is not a final defense/submission certificate.</p><p><a href="'+defense_pdf+'">Open proposal-defense PDF in Google Drive →</a> · <a href="'+defense_pptx+'">Open editable PPTX →</a></p><div style="height:70vh;min-height:450px"><iframe title="PhD proposal-defense PDF" style="width:100%;height:100%;border:1px solid #ccd;border-radius:10px" loading="lazy" src="https://drive.google.com/file/d/'+esc(proposal["pdf_seq16_drive_id"])+'/preview"></iframe></div><p>Google Drive permissions or browser privacy settings may block embedded preview; use the direct link above.</p><p><a href="../index.html">← Hydropower research page</a></p></main>'
    write(out,"researchers/fabin-gurung/websites/hydropower-phd/proposal-defense/index.html",shell("Hydropower Proposal Defense",defense_body,5))
    # Compatibility URLs preserve the legacy demo navigation without running old Next.js code.
    for old_path,label,target in (
        ("aec/index.html","AEC research",sitebase+"/researchers/fabin-gurung/websites/aec/"),
        ("hydropower/index.html","Hydropower PhD research",sitebase+"/researchers/fabin-gurung/websites/hydropower-phd/"),
        ("hydropower/proposal-defense/index.html","Hydropower proposal defense",sitebase+"/researchers/fabin-gurung/websites/hydropower-phd/proposal-defense/"),
    ):
        alias_body='<main class="wrap hero"><div class="eyebrow">Preserved legacy website route</div><h1>'+esc(label)+'</h1><p class="lead">The GitHub source site now has a new unified researcher subpage. The original research demo assets remain preserved and directly navigable.</p><p><a href="'+esc(target)+'">Open current research subpage →</a></p></main>'
        write(out,old_path,shell("Legacy route to "+label,alias_body,old_path.count("/")))
    manoj_debts=[d for d in debts if d.get("audit_slug")=="manoj-bhandari" and d.get("status") in ("OPEN","HOLD")]
    audit_root="audits/02-thesis/manoj-bhandari/"
    manoj_certificate=manoj_audit["verified_certificate"]
    audit_links=f'<a href="{drive_url(manoj_certificate["stable_current_pdf_drive_id"])}">Open current certificate PDF →</a>'
    audit_summary=f'<main class="wrap hero"><div class="eyebrow">Direct-child Drive audit · certificate only</div><h1>Manoj Bhandari</h1><p class="lead">Verified certificate authority: {esc(manoj_certificate["title_from_certificate_not_separately_verified_thesis_current"])}</p><p>{esc(manoj_certificate["state"])}</p><div class="notice">No independently verified active thesis workspace was found in the audited child. A certificate alone does not authorize a researcher lane or site.</div><p>{audit_links}</p><p><a href="debts/index.html">Review Manoj authority hold →</a></p></main>'
    write(out,audit_root+"index.html",shell("Manoj Bhandari Audit",audit_summary,3))
    manoj_cards="".join(f'<article class="card"><span class="badge">{esc(d["status"])}</span><h3>{esc(d["title"])}</h3><p>{esc(d["description"])}</p><ul>{evidence_html(d)}</ul><p><strong>Close when:</strong> {esc(d["close_when"])}</p></article>' for d in manoj_debts)
    manoj_body=f'<main class="wrap hero"><div class="eyebrow">Direct-child audit · governed hold</div><h1>Manoj Bhandari — Authority Debts</h1><p class="lead">This is not an active researcher workspace. No thesis source, Discussion, Presentation or website may be invented.</p><div class="grid">{manoj_cards}</div><p><a href="../index.html">← Back to Manoj audit</a></p></main>'
    write(out,audit_root+"debts/index.html",shell("Manoj Bhandari Debts",manoj_body,4))
    avishek_debts=[d for d in debts if d.get("audit_slug")=="avishek-kumar-mandal" and d.get("status") in ("OPEN","HOLD")]
    avishek_root="audits/02-thesis/avishek-kumar-mandal/"
    draft=avishek_audit["verified_source"]
    avishek_body=f'<main class="wrap hero"><div class="eyebrow">Direct-child Drive audit · first-draft intake</div><h1>Avishek Kumar Mandal</h1><p class="lead">{esc(draft["title_from_user_uploaded_draft"])}</p><div class="notice">One preserved first draft, not an approved current thesis. Reported Prism LaTeX/PDF are unavailable and were not promoted. No active researcher branch created.</div><p><a href="{drive_url(draft["draft_docx_drive_id"])}">Open original first-draft DOCX →</a></p><p><a href="debts/index.html">Open authority and methodology holds →</a></p></main>'
    write(out,avishek_root+"index.html",shell("Avishek Kumar Mandal Audit",avishek_body,3))
    avishek_cards="".join(f'<article class="card"><span class="badge">{esc(d["status"])}</span><h3>{esc(d["title"])}</h3><p>{esc(d["description"])}</p><ul>{evidence_html(d)}</ul><p><strong>Close when:</strong> {esc(d["close_when"])}</p></article>' for d in avishek_debts)
    avishek_debt_body=f'<main class="wrap hero"><div class="eyebrow">Direct-child audit · governed holds</div><h1>Avishek Kumar Mandal — Authority Debts</h1><div class="grid">{avishek_cards}</div><p><a href="../index.html">← Back to Avishek audit</a></p></main>'
    write(out,avishek_root+"debts/index.html",shell("Avishek Authority Debts",avishek_debt_body,4))
    inventory_rows="".join(f'<tr><td>{row["position"]}</td><td>{esc(row["name"])}</td><td class="code">{esc(row["drive_id"])}</td></tr>' for row in root_rescan["children"])
    extra=root_rescan["newly_observed_vs_previous_inventory"]
    extra_text=", ".join(x["name"] for x in extra) or "None"
    root_body=f'<main class="wrap hero"><div class="eyebrow">02_Thesis · direct-child rescan</div><h1>Drive folder inventory</h1><p class="lead">{root_rescan["current_inventory_count"]} direct children. Newly observed vs previous inventory: {esc(extra_text)}. An inventory addition does not prove a new creation date.</p><section class="section"><h2>Provider order</h2><table><thead><tr><th>#</th><th>Folder</th><th>Drive ID</th></tr></thead><tbody>{inventory_rows}</tbody></table></section><p><a href="manoj-bhandari/index.html">Manoj audit</a> · <a href="avishek-kumar-mandal/index.html">Avishek audit</a></p></main>'
    write(out,"audits/02-thesis/index.html",shell("02 Thesis Inventory",root_body,2))
    # Independent direct-child audit surfaces; these do not create researcher branches.
    audited_names={
        "rural-road-maintenance":"Rural Road Maintenance",
        "safal-dawadi":"Safal Dawadi",
        "saugat-paneru":"Saugat Paneru",
        "nabin-bista":"Nabin Bista",
        "krishna-kumar-gupta":"Krishna Kumar Gupta",
        "shisheer-kc":"Shisheer KC",
        "sunil-rana":"Sunil Rana",
        "fabin-gurung":"Fabin Gurung",
        "master-index":"00 Master Index"
    }
    source_showcase={
        "rural-road-maintenance":("Preferred archived proposal deck","1F-BfaUV5DcHTIO240npPVYuRUNgnaYDc"),
        "safal-dawadi":("v1.9 controlled qualitative review PDF","1R9lRxDfgrvB1-s-o4-Y7GuN56zeD5itb"),
        "saugat-paneru":("CP114 exact-TNR production manuscript","1aFVnwamHhp2Xpjmg10UfMPBwK031HMTh"),
        "nabin-bista":("Current Google Docs manuscript","1v5QKdtwFVmvl5QVhq1jaWSdKfXj1YidGxNzzpKVu-hU"),
        "krishna-kumar-gupta":("v0.3.5 working thesis PDF","1zHKtBKkCIDG_fGQvFCLzmLHP7uzJ25x0"),
        "shisheer-kc":("CKPT14 controlled baseline","1ZjOECL8NKfRKBfcyeyiERN1HEZTK_5_r"),
        "sunil-rana":("Working v0.1 DOCX","1beFNMsWUkMXS-OTnvt1x0Uiud1N4okGg"),
        "fabin-gurung":("v0.9 working MSc Structural thesis","1LBt3R4u35BxhKjOGoX8YflP7zFJutxBk"),
        "master-index":("Thesis-wide control tower","1jc6WIqXbAixAYYndeB2Idw59fAzjBbnDKlq49THeu_A")
    }
    for slug,audit in batch_audits.items():
        display=audited_names[slug]
        title=audit.get("title") or audit.get("title_from_current_pdf") or audit.get("title_from_historical_proposal") or "Unverified title"
        status=audit.get("classification","AUDITED")
        items=audit.get("unresolved",[])
        debt_rows=[d for d in debts if d.get("audit_slug")==slug or d.get("researcher_id")==audit.get("researcher_id") and audit.get("researcher_id")]
        count=len(debt_rows)
        label,source_id=source_showcase[slug]
        warning='<div class="notice">This is a provider-grounded classification, not approval to alter a scientific manuscript, enroll a researcher, or release a submission.</div>'
        open_items="".join(f'<li>{esc(x)}</li>' for x in items)
        root=f"audits/02-thesis/{slug}/"
        body=f'<main class="wrap hero"><div class="eyebrow">Drive audit · {esc(audit["direct_child"])}</div><h1>{esc(display)}</h1><p class="lead">{esc(title)}</p><p><span class="badge">{esc(status)}</span></p>{warning}<section class="section"><h2>Verified source</h2><p><a href="{drive_url(source_id)}">{esc(label)} →</a></p><p><a href="https://drive.google.com/drive/folders/{esc(audit["root_folder_id"])}">Open original Drive folder →</a></p></section><section class="section"><h2>Open boundaries</h2><ul>{open_items}</ul></section><p><a href="debts/index.html">{count} associated debt item(s) — open debt subpage →</a></p></main>'
        write(out,root+"index.html",shell(f"{display} Audit",body,3))
        cards="".join(f'<article class="card"><span class="badge">{esc(d["status"])}</span><h3>{esc(d["debt_id"])} — {esc(d["title"])}</h3><p>{esc(d["description"])}</p><ul>{evidence_html(d)}</ul><p><strong>Close when:</strong> {esc(d["close_when"])}</p></article>' for d in debt_rows)
        db=f'<main class="wrap hero"><div class="eyebrow">Direct-child audit · governed debt register</div><h1>{esc(display)} — Research Debts</h1><p class="lead">Scientific and administrative holds are explicit. This page does not authorize resuming protected work.</p><div class="grid">{cards}</div><p><a href="../index.html">← Back to {esc(display)} audit</a></p></main>'
        write(out,root+"debts/index.html",shell(f"{display} Debts",db,4))
    active_debt_cards=""
    resolved_debt_cards=""
    for d in debts:
        owner=f' · {esc(d.get("researcher_slug") or d.get("audit_slug"))}' if d.get("researcher_slug") or d.get("audit_slug") else ""
        detail=""
        if d.get("audit_slug") in ("manoj-bhandari","avishek-kumar-mandal",*batch_audits.keys()):
            detail=f'<p><a href="../audits/02-thesis/{esc(d["audit_slug"])}/debts/index.html">Open direct-child audit debt subpage →</a></p>'
        elif d.get("researcher_slug"):
            detail=f'<p><a href="../researchers/{esc(d["researcher_slug"])}/debts/index.html">Open researcher debt subpage →</a></p>'
        card=f'<article class="card"><span class="badge">{esc(d["status"])}</span><h3>{esc(d["debt_id"])}{owner}</h3><h3>{esc(d["title"])}</h3><p>{esc(d["description"])}</p><ul>{evidence_html(d)}</ul><p><strong>Close when:</strong> {esc(d["close_when"])}</p>{detail if d["status"]!="CLOSED" else ""}</article>'
        if d["status"]=="CLOSED": resolved_debt_cards+=card
        else: active_debt_cards+=card
    debt_page=f'<main class="wrap hero"><div class="eyebrow">Research debt / holds</div><h1>Open debts and governed holds</h1><p class="lead">Only OPEN/HOLD items require action. HOLD items are not permission to resume them.</p><div class="grid">{active_debt_cards}</div><section class="section"><h2>Resolved readbacks and closed items</h2><div class="grid">{resolved_debt_cards}</div></section></main>'
    write(out,"debts/index.html",shell("Research Debts",debt_page,1))
    workspace=f'''<main class="wrap hero"><div class="eyebrow">Repository field</div><h1>Workspace</h1><p class="lead">This repository is a code-and-pointer control plane for R&D. It is not the document warehouse.</p><section class="section"><div class="kvs"><div>Main</div><div>Portal code, shared controls, researcher registry, schemas, Drive/GitHub pointers.</div><div>Discussion lane</div><div>Google Doc ID/link and automation metadata only; discussion prose remains in Drive.</div><div>LaTeX lane</div><div>.tex/.bib/build code; compiled PDF is uploaded to Drive.</div><div>Presentation lane</div><div>TypeScript/PptxGenJS/YAML/JSON/HTML/CSS/SVG; generated PPTX/PDF is uploaded to Drive.</div><div>Archive</div><div>Git history plus legacy branches classified read-only.</div></div></section><section class="section"><h2>Branch state</h2><p>{len(branches["archived_legacy"])} legacy refs are archived under <strong>archive/</strong>. The model defines {len(branches["active_researcher_lanes"])} legacy-compatible full-repository branch refs (researcher folders and current code share main) plus {len(branches.get("active_website_modules",[]))} verified optional website lanes.</p></section></main>'''
    workspace=workspace.replace("</main>",'<section class="section"><h2>Additional audited Drive children</h2><p><a href="../audits/02-thesis/index.html">02_Thesis — rescan inventory (18 direct children) →</a></p><p><a href="../audits/02-thesis/manoj-bhandari/index.html">Manoj Bhandari — certificate-only audit →</a></p><p><a href="../audits/02-thesis/avishek-kumar-mandal/index.html">Avishek Kumar Mandal — first-draft intake audit →</a></p><p><a href="../audits/02-thesis/rural-road-maintenance/index.html">Rural Road Maintenance — archive-intake audit →</a></p><p><a href="../audits/02-thesis/safal-dawadi/index.html">Safal Dawadi — CM thesis audit →</a></p><p><a href="../audits/02-thesis/saugat-paneru/index.html">Saugat Paneru — CP114 audit →</a></p><p><a href="../audits/02-thesis/nabin-bista/index.html">Nabin Bista — live Docs audit →</a></p><p><a href="../audits/02-thesis/krishna-kumar-gupta/index.html">Krishna Kumar Gupta — v0.3.5 audit →</a></p><p><a href="../audits/02-thesis/shisheer-kc/index.html">Shisheer KC — CKPT14 baseline and CKPT15 candidate →</a></p><p><a href="../audits/02-thesis/sunil-rana/index.html">Sunil Rana — scientific review →</a></p><p><a href="../audits/02-thesis/fabin-gurung/index.html">Fabin Gurung — v0.9 AEC manuscript →</a></p><p><a href="../audits/02-thesis/master-index/index.html">00 Master Index — shared thesis infrastructure →</a></p></section></main>')
    write(out,"workspace/index.html",shell("Workspace",workspace,1))
    cards=""
    for name,c in controls.items():
        slug=name.lower().replace("latex","latex")
        cards+=f'<article class="card"><h3>{name}</h3><p>Control ID: <span class="code">{esc(c["control_id"])}</span></p><a href="{slug}/index.html">Open control →</a></article>'
    write(out,"controls/index.html",shell("Controls",f'<main class="wrap hero"><div class="eyebrow">Shared control towers</div><h1>One format for every researcher</h1><p class="lead">Researcher lanes inherit these contracts so ChatGPT does not invent a new workflow per researcher.</p><div class="controls">{cards}</div></main>',1))
    for name,c in controls.items():
        slug=name.lower()
        body=f'<main class="wrap hero"><div class="eyebrow">Shared control</div><h1>{name}</h1><div class="kvs"><div>Control ID</div><div class="code">{esc(c["control_id"])}</div><div>Status</div><div>{esc(c["status"])}</div><div>Branch pattern</div><div class="code">{esc(c.get("branch_pattern","researcher/<slug>/latex"))}</div><div>Authority</div><div>{esc(c.get("authority",c.get("authority_path","MODULE_AUTHORITY")))}</div></div><section class="section"><h2>Workflow</h2><ol>'+''.join(f'<li>{esc(x)}</li>' for x in c.get("workflow",c.get("change_flow",[])))+'</ol></section></main>'
        if slug=="latex":
            fmt=load(Path("controls/latex/format-authorities.json"))
            rule=load(Path("controls/latex/pu-msc-format.rules.json"))
            migration=load(Path("controls/latex/migration-status.json"))
            bcontract=load(Path("controls/latex/build-contract.json"))
            qcontract=load(Path("controls/latex/qa-contract.json"))
            rcontract=load(Path("controls/latex/release-contract.json"))
            basegit=REPO_URL+"/blob/main/controls/latex/"
            contract_links="".join('<li><a href="'+esc(basegit+p)+'">'+esc(p)+' →</a></li>' for p in ("README.md","format-authorities.json","pu-msc-format.rules.json","build-contract.json","qa-contract.json","release-contract.json","migration-status.json"))
            steps="".join('<div class="node">'+esc(s.replace("_"," ").title())+'</div>'+('<div class="arrow">→</div>' if i<len(bcontract["build_stages"])-1 else "") for i,s in enumerate(bcontract["build_stages"]))
            fmtitems="".join('<li>'+esc(str(x["key"]).replace("_"," ").title())+': <strong>'+esc(x["value"])+'</strong> · '+esc(x["verification"])+'</li>' for x in rule["obligations"])
            qaitems="".join('<li>'+esc(x)+'</li>' for x in qcontract["whole_document_render"])
            repo_name="FabinGurung/JP_Research-and-Development"
            sourceitems="".join('<li><a href="'+esc(x.get("url") or "https://github.com/"+x.get("repository",repo_name)+"/blob/main/"+x.get("path",""))+'">'+esc(x["role"])+' — '+esc(x.get("observed_version",x.get("observed_version","R&D executable")))+ '</a> · '+esc(x["status"])+'</li>' for x in fmt["sources"])
            bridge='<section class="section"><h2>Control inheritance</h2><div class="flow">'+steps+'</div><p>A7 global bootstrap → R&D module and shared LaTeX control → project configuration → admitted manuscript → build and independent QA → Google Drive readback → separately governed A9 registration.</p></section>'
            bridge+='<section class="section"><h2>Original authorities and provenance</h2><ul>'+sourceitems+'</ul><p class="notice">Original Drive formatting and scientific controls continue to govern unresolved rules; machine bridge is not a full university-format certification.</p></section>'
            bridge+='<section class="section"><h2>Format selection</h2><p>'+esc(rule["discovered_unique_rule_ids"])+' distinct PU rule identifiers indexed; '+esc(migration["format_rule_ids_interpreted"])+' selected interpretations; the remaining original obligations are not yet automated.</p><ul>'+fmtitems+'</ul></section>'
            bridge+='<section class="section"><h2>Build and QA gates</h2><p>XeLaTeX → Biber → XeLaTeX → XeLaTeX. A successful code gate is not a thesis compile, visual approval, scientific approval or Drive publication.</p><ul>'+qaitems+'</ul></section>'
            central=load(Path("controls/latex/tower.json"))
            inheritance=load(Path("registry/latex-inheritance.json"))
            amendments=load(Path("controls/latex/change-register.json"))
            researcher_entries="".join('<li><a href="'+esc(REPO_URL+"/blob/main/registry/latex-inheritance.json")+'">'+esc(x["researcher_id"]+" / "+x["slug"])+'</a> — shared base '+esc(x["template"])+'; '+esc(x["configuration_status"])+'</li>' for x in inheritance["researchers"])
            bridge+='<section class="section"><h2>One template for every researcher</h2><p><strong>ONE SOURCE OF TRUTH:</strong> <a href="'+esc(REPO_URL+"/blob/main/controls/latex/tower.json")+'">canonical tower.json</a> and <a href="'+esc(REPO_URL+"/blob/main/controls/latex/template/pumlsc-shared.sty")+'">one shared LaTeX .sty template</a>. No person has a fork of this baseline. A7 is routing only.</p><p>'+str(len(inheritance["researchers"]))+' researchers inherit this shared template; personal manuscript metadata and explicit additions are parameters, not rival control towers.</p><details><summary>Every researcher and inherited source</summary><ul>'+researcher_entries+'</ul></details></section>'
            bridge+='<section class="section"><h2>Canonical LaTeX controls: source and validation</h2><p>All eleven researchers inherit this ONE tower. Formatting, authorial integrity, technical validation and scientific review have separate responsibilities.</p><div class="grid">'
            bridge+='<article class="card"><h3>1. Shared PU template</h3><a href="'+esc(REPO_URL+"/blob/main/controls/latex/template/pumlsc-shared.sty")+'">Open .sty source →</a></article>'
            bridge+='<article class="card"><h3>2. Semantic integrity</h3><a href="semantics/index.html">Read human-writing and evidence rules →</a></article>'
            bridge+='<article class="card"><h3>3. Validation Python</h3><a href="'+esc(REPO_URL+"/blob/main/scripts/latex/check_authorial_voice.py")+'">Read executable checker →</a></article>'
            bridge+='<article class="card"><h3>4. PDF technical QA</h3><a href="'+esc(REPO_URL+"/blob/main/controls/latex/qa-contract.json")+'">Read QA contract →</a></article>'
            bridge+='<article class="card"><h3>5. Version/change lineage</h3><a href="'+esc(REPO_URL+"/blob/main/controls/latex/change-register.json")+'">Read amendment ledger →</a></article>'
            bridge+='</div><p><a href="semantics/index.html">Semantic validation walkthrough →</a> · <a href="'+esc(REPO_URL+"/blob/main/registry/latex-inheritance.json")+'">11-researcher inheritance mapping →</a></p></section>'
            bridge+='<section class="section"><h2>Safal LaTeX chat handover and runnable Linux preview</h2><p><a href="'+esc(REPO_URL+"/blob/main/docs/HANDOVER_SAFAL_DAWADI_LATEX_EXECUTION_20261009.md")+'">Open full governed execution/handover for Safal v1.9 →</a></p><p>The previously recorded v1.9 Local-seq15 state is historical; Safal admitted Git source and v1.12 Drive review links are now listed on the researcher subpage. After byte-verified source admission, the shared build script supports <code>check</code>, <code>preview</code> (explicit non-production Tinos), and <code>compile</code> (licensed Times New Roman only). No full PU parity or scientific approval is implied.</p></section>'
            bridge+='<section class="section"><h2>Shared fixes and numbered local amendments</h2><p>Common rules occupy the 001–100 namespace only as implemented; new tracked proposals start at <strong>101</strong>. A formatting improvement from any thesis must enter the <a href="'+esc(REPO_URL+"/blob/main/controls/latex/change-register.json")+'">one central amendment ledger</a> and is either promoted into the shared .sty after regression QA or logged as a justified researcher-only extension. Local exceptions never duplicate the core.</p><p>Next unallocated ID: '+esc(amendments["next_number"])+'; current recorded amendments: '+str(len(amendments["entries"]))+'. <a href="'+esc(REPO_URL+"/blob/main/controls/latex/extension-registry.json")+'">Project extension index →</a></p></section>'
            parity=load(Path("controls/latex/pu-format-parity-audit.json"))
            par_rows="".join('<tr><td>'+esc(x["id"])+'</td><td>'+esc(x["title"])+'</td><td>'+esc(x["parity_status"])+'</td><td>'+esc(x["evidence_note"])+'</td></tr>' for x in parity["per_rule"])
            summary=parity["counts"]
            bridge+='<section class="section"><h2>Full PU formatting source-parity audit</h2><p><strong>144 / 144 approved Drive v1.13 source rule IDs mapped.</strong> The original has no PU-FMT-076. Implementation status: '+str(summary["source_declared"])+' source-declared but not PDF verified; '+str(summary["partial_or_policy"])+' partial/policy; '+str(summary["missing_or_unverified"])+' not implemented or unverified. <strong>Zero production-approved PDF format tests</strong> (not a certification).</p><p><a href="'+esc(REPO_URL+"/blob/main/controls/latex/pu-format-parity-audit.json")+'">Inspect each rule and audit evidence in GitHub →</a></p><details><summary>All 144 rules and outstanding parity disposition</summary><div class="code" style="overflow-x:auto"><table style="width:100%;border-collapse:collapse"><thead><tr><th>PU rule</th><th>Subject</th><th>Evidence status</th><th>Explanation</th></tr></thead><tbody>'+par_rows+'</tbody></table></div></details></section>'
            bridge+='<section class="section"><h2>Approved Q1B / Q2A / Q3A</h2><p><strong>Q1:</strong> Historical Q1B selected the v1.9 seq15 source lineage as its target; later Git/source-admission and formatting-only review changes must be checked against current owning controls. This 2026-10-09 decision snapshot is not a statement of the newest PDF, source hash, approval or A9 cursor.</p><p><strong>Q2:</strong> PRE = earlier Git commit, POST = new non-force commit. Major accepted releases receive annotated Git tags once tag-write is supported; <strong>no routine new snapshot branches</strong>. All historical refs remain preserved.</p><p><strong>Q3:</strong> Admitted academic LaTeX manuscript source (.tex, .bib) belongs under each researcher in this R&D Git repository. Produce normal, evidence-grounded academic writing without internal AI/workflow QA narration or fabricated research.</p><p><a href="'+esc(REPO_URL+"/blob/main/docs/LATEX_Q1B_Q2A_Q3A_GOVERNED_CHANGE_20261009.md")+'">Read source change register →</a></p></section>'
            bridge+='<section class="section"><h2>Release and migration status</h2><p><strong>Bridge:</strong> '+esc(migration["status"])+'</p><p><strong>Cutover:</strong> '+esc(migration["cutover"])+'</p><p><strong>Source states:</strong> '+esc(", ".join(rcontract["states"]))+'</p><p><a href="safal-dawadi/index.html">Safal Dawadi control and release gate →</a> · <a href="../../researchers/safal-dawadi/latex/index.html">Safal researcher workspace →</a></p><h3>Source files</h3><ul>'+contract_links+'</ul></section>'
            body=body.replace("</main>",bridge+"</main>")
        if slug=="latex":
            sem=load(Path("controls/latex/authorial-voice-policy.json"))
            items="".join('<li><strong>'+esc(rule["key"].replace("_"," ").title())+'</strong> — '+esc(rule["requirement"])+'</li>' for rule in sem["rules"])
            sources=[
                ("Canonical tower","controls/latex/tower.json"),
                ("Shared .sty template","controls/latex/template/pumlsc-shared.sty"),
                ("Semantic policy","controls/latex/authorial-voice-policy.json"),
                ("Python semantic checker","scripts/latex/check_authorial_voice.py"),
                ("Template inheritance validator","scripts/latex/validate_shared.py"),
                ("Universal build preflight","scripts/latex/universal_preflight.py"),
                ("Full PDF technical QA","scripts/latex/pdf_technical_qa.py"),
                ("Central amendment register","controls/latex/change-register.json"),
                ("All researchers' inheritance","registry/latex-inheritance.json"),
            ]
            links="".join('<li><a href="'+esc(REPO_URL+"/blob/main/"+p)+'">'+esc(title)+' →</a></li>' for title,p in sources)
            semantics='<main class="wrap hero"><div class="eyebrow">The ONE R&D LaTeX tower · all researchers</div><h1>Manuscript semantics and validation</h1>'
            semantics+='<p class="lead">Formatting lives in the shared .sty; scientific meaning and academic authorship are reviewed by humans, assisted by advisory validation code. No Safal-only research facts become universal.</p>'
            semantics+='<section class="section"><h2>Researcher workflow</h2><div class="flow"><div class="node">Authentic field records</div><div class="arrow">→</div><div class="node">Researcher-owned source</div><div class="arrow">→</div><div class="node">Semantic review</div><div class="arrow">→</div><div class="node">One PU template</div><div class="arrow">→</div><div class="node">PDF + visual QA</div></div></section>'
            semantics+='<section class="section"><h2>One tower: direct machine-code links</h2><ul>'+links+'</ul><p><code>python3 scripts/latex/check_authorial_voice.py --self-test</code></p><p><code>python3 scripts/latex/check_authorial_voice.py --researcher &lt;researcher-slug&gt; --json</code></p><p>Results are advisory warnings, not corrections or scientific verification.</p></section>'
            semantics+='<section class="section"><h2>Shared authorial and evidence rules</h2><ol>'+items+'</ol></section>'
            semantics+='<section class="section"><h2>What Safal v1.11–v1.12 contributed</h2><p><strong>Reusable:</strong> authentic writing perspective, descriptive photographic captions, observed-versus-verified rework, source-first versions, and an opt-in cover spacing helper. <strong>Project-only:</strong> Lamachur, all individual photos, exclusion of road work, the 30pt cover value and Safal’s scientific interpretations. Other researchers must never inherit those facts.</p></section>'
            semantics+='<section class="section"><h2>Independent release gates</h2><p>Passing code tests is not a completed scientific audit, university-format certification or supervisor approval. The existing full PU rule-parity work remains open. <a href="../index.html">← Back to shared LaTeX tower</a></p></section></main>'
            write(out,"controls/latex/semantics/index.html",shell("LaTeX Semantics",semantics,3))
        write(out,f"controls/{slug}/index.html",shell(name,body,2))
    saf=load(Path("controls/projects/safal-dawadi.latex.json"))
    pub=saf["source_states"]["first_drive"]
    lane_items="".join('<li><a href="'+branch_url(v)+'">'+esc(k.title())+' branch →</a> '+esc(v)+'</li>' for k,v in saf["branches"].items() if k in ("discussion","latex","presentation"))
    gate_rows="".join('<div>'+esc(k.replace("_"," ").title())+'</div><div><span class="badge">'+esc(v)+'</span></div>' for k,v in saf["gates"].items())
    safal_body='<main class="wrap hero"><div class="eyebrow">RSH-010 · Project-specific LaTeX build authority</div><h1>Safal Dawadi — LaTeX control</h1><p class="lead">A7 routes; R&D owns reusable build controls; Drive retains approved PU formatting, scientific evidence and compiled PDFs.</p><div class="notice">Source admission and the formatting-only review are separately recorded in the current Git project metadata. Technical compilation does not establish scientific approval, full Pokhara University formatting certification, Drive publication or a new A9 Main acknowledgment.</div><section class="section"><h2>Existing three functional branches</h2><ul>'+lane_items+'</ul><p>The branches are old template refs, not his imported manuscript.</p></section><section class="section"><h2>Drive v1.9 review candidate</h2><div class="kvs"><div>Published source ZIP</div><div><a href="'+drive_url(pub["source_zip"])+'">Open Drive ZIP →</a></div><div>42-page review PDF</div><div><a href="'+drive_url(pub["pdf"])+'">Open Drive PDF →</a></div><div>Later local reconciled build</div><div><span class="badge">HOLD · not mirrored</span></div><div>A9 Library</div><div>Local seq15 reported; Main ACK cursor5 held</div></div></section><section class="section"><h2>Release gates</h2><div class="kvs">'+gate_rows+'</div></section><section class="section"><h2>R&D control source</h2><p><a href="https://github.com/FabinGurung/JP_Research-and-Development/tree/resource/control/latex/v004-20261009">Shared LaTeX control release v004 (whole repository snapshot) →</a></p><p><a href="https://github.com/FabinGurung/JP_Research-and-Development/blob/main/controls/latex.control.json">Shared LaTeX rules →</a> · <a href="https://github.com/FabinGurung/JP_Research-and-Development/blob/main/controls/projects/safal-dawadi.latex.json">Safal control machine JSON →</a> · <a href="https://github.com/FabinGurung/JP_Research-and-Development/blob/main/docs/LATEX_CONTROL_OWNERSHIP.md">Source and ownership runbook →</a></p></section><section class="section"><h2>Original authoritative controls</h2><p><a href="https://docs.google.com/document/d/'+esc(saf["original_drive"]["pu_format"])+'/edit">PU formatting v1.13 →</a> · <a href="https://docs.google.com/document/d/'+esc(saf["original_drive"]["thesis_control"])+'/edit">Thesis control v1.23 →</a></p></section></main>'

    current=saf["current_source_manifest_candidate"]
    oct_observ='<section class="section"><h2>Current source-manifest Midterm candidate</h2><p>October 2026 <strong>v1.2 Midterm</strong> — controlled 28-page preview, not production. Times New Roman remains unavailable and Tinos fallback was used. These files are Drive candidates, not admitted Git source.</p><ul><li><a href="'+esc(drive_url(current["source_zip_id"]))+'">Manifest-designated v1.2 source ZIP →</a></li><li><a href="'+esc(drive_url(current["pdf_id"]))+'">Manifest-designated v1.2 preview PDF →</a></li></ul><p>The older Midterm v1.2 and later Final Thesis v1.9 are different stages. The manifest pointer here is historical and must not supersede the newest source or formatting review. A9 Main acknowledgments and scientific approval require separate live provider verification.</p></section>'
    safal_body=safal_body.replace("</main>",oct_observ+"</main>")
    # Historic Safal control URL retained for compatibility; no second tower page.
    safal_body='<main class="wrap hero"><h1>Safal LaTeX project configuration</h1><p>There is one shared R&D LaTeX control tower and one base template. Safal owns only project metadata, scientific evidence and any centrally registered extensions.</p><p><a href="../index.html">Open the single canonical LaTeX control tower →</a></p><p><a href="../../../researchers/safal-dawadi/latex/index.html">Open Safal project status and configuration →</a></p></main>'
    write(out,"controls/latex/safal-dawadi/index.html",shell("Safal Project Configuration",safal_body,3))
    scoped=load(Path("researchers/safal-dawadi/latex/control.json"))
    baseline=load(Path("researchers/safal-dawadi/latex/source-baseline.json"))
    research_body='<main class="wrap hero"><div class="eyebrow">Researcher / RSH-010 / configuration inherits single shared LaTeX</div><h1>Safal Dawadi — source governance</h1><p class="lead">Project-specific control inherits the reusable R&D operational tower; the approved Drive project remains the source for science and PU formatting.</p><div class="notice">SELECTED TARGET: Safal v1.9 Local seq15, 42-page reconciled build. Same-ID Drive mirror/hash is pending, so manuscript source is not yet imported and no new production PDF or A9 ACK is claimed.</div><section class="section"><h2>Active configuration</h2><div class="kvs"><div>Researcher</div><div>'+esc(scoped["researcher_id"])+'</div><div>Citation style</div><div>'+esc(scoped["citation_style"])+'</div><div>Stage</div><div>'+esc(scoped["document_stage"])+' — verify in Drive</div><div>Source admission</div><div>'+esc(scoped["source_admission"])+'</div><div>First upload hash (not selected)</div><div class="code">'+esc(baseline["first_drive_published"]["source_sha256_reported"])+' (older first v1.9 build)</div><div>Local candidate</div><div>'+esc(baseline["later_local_reported"]["drive_publication"])+'</div><div>A9 Local/Main</div><div>seq15 reported; Main cursor5 held</div></div></section><section class="section"><h2>Provider and source links</h2><ul><li><a href="'+esc(REPO_URL+'/blob/main/researchers/safal-dawadi/latex/control.json')+'">Project configuration in Git →</a></li><li><a href="'+esc(REPO_URL+'/blob/main/researchers/safal-dawadi/latex/source-baseline.json')+'">Source conflict register →</a></li><li><a href="../../../controls/latex/index.html">Shared LaTeX control tower →</a></li><li><a href="'+esc(drive_url(baseline["first_drive_published"]["source_zip_id"]))+'">Drive v1.9 source ZIP →</a></li><li><a href="'+esc(drive_url(baseline["first_drive_published"]["pdf_id"]))+'">Drive v1.9 review PDF →</a></li></ul></section><section class="section"><h2>Exact next boundary</h2><p>User selected latest v1.9 Local seq15. Verify actual final same-ID Drive ZIP/PDF bytes and reported SHA-256, import faithful admitted LaTeX into R&D Git, compile with the shared template, run full-page QA, and preserve Main cursor5 until separately acknowledged.</p></section></main>'

    current_candidate=baseline["latest_manifest_designated_candidate"]
    research_body=research_body.replace("</main>",'<section class="section"><h2>Current manifest-designated Midterm preview</h2><p>October 2026 v1.2 Midterm; 28 pages, non-production Tinos fallback. No new empirical evidence or university font certification. <a href="'+esc(drive_url(current_candidate["source_zip_id"]))+'">Source ZIP →</a> · <a href="'+esc(drive_url(current_candidate["pdf_id"]))+'">Preview PDF →</a></p><h3>Parallel v1.9 QA review</h3><p>42-page Local seq15 latest review explicitly selected (Q1 B); same-ID Drive source/PDF mirror and SHA readback still required before Git admission. Main ACK for seq15 not independently verified. Main registry last recorded Safal row remains seq2.</p></section></main>')
    # Supersede old v1.9-only page text with the verified latest registry review.
    current_safal=next(r for r in researchers if r["slug"]=="safal-dawadi")
    latest=current_safal["latest_review"]
    latest_source=REPO_URL+"/tree/"+latest["branch"]+"/"+latest["manuscript_path"]
    research_body='<main class="wrap hero"><div class="eyebrow">RSH-010 · exact source + Drive review pointers</div>'
    research_body+='<h1>Safal Dawadi — LaTeX source and validation</h1><p class="lead">The researcher-specific source inherits one shared PU LaTeX template and the universal semantic/evidence policy.</p>'
    research_body+='<div class="notice"><strong>'+esc(latest["version"])+' is the current technical review.</strong> Scientific and supervisor approval, full university parity and A9 Main closeout remain independent holds.</div>'
    research_body+='<section class="section"><h2>Current source and derived output</h2>'
    research_body+='<p><a href="'+esc(latest_source)+'">Open latest versioned manuscript branch →</a></p>'
    research_body+='<p><a href="'+esc(drive_url(latest["pdf_drive_id"]))+'">Open technical review PDF in Drive →</a> · <a href="'+esc(drive_url(latest["source_zip_drive_id"]))+'">Open private source ZIP in Drive →</a></p>'
    research_body+='<p><a href="'+esc(REPO_URL+"/tree/"+latest["previous_branch"]+"/researchers/safal-dawadi/latex/manuscript")+'">Open preserved previous Git source →</a></p></section>'
    research_body+='<section class="section"><h2>Shared controls (used by all researchers)</h2><p><a href="../../../controls/latex/index.html">Single LaTeX tower →</a> · <a href="../../../controls/latex/semantics/index.html">Semantics and validation →</a></p><p>The Safal-only 30pt cover spacing and omission of road work are not imposed on other researchers.</p></section>'
    research_body+='<section class="section"><h2>Lineage</h2><p><a href="'+esc(REPO_URL+"/blob/main/researchers/safal-dawadi/latex/control.json")+'">Historical project control →</a> · <a href="'+esc(REPO_URL+"/blob/main/registry/researchers.json")+'">Latest version pointers →</a></p><p>Legacy v1.2 Midterm and v1.9 review states remain in source history; they are not the current v1.12 review.</p></section></main>'
    write(out,"researchers/safal-dawadi/latex/index.html",shell("Safal LaTeX Governance",research_body,3))

    how=f'''<main class="wrap hero"><div class="eyebrow">ChatGPT operating path</div><h1>How to use this repository</h1><section class="section"><div class="flow"><div class="node">Choose researcher</div><div class="arrow">→</div><div class="node">Choose lane</div><div class="arrow">→</div><div class="node">Read shared control</div><div class="arrow">→</div><div class="node">Work in branch</div></div></section><section class="section"><h2>External output flow</h2><p class="lead">Build/render → upload output to Google Drive → read back the Drive ID/link → update the lane pointer JSON → commit. Git commit history replaces routine duplicate PRE/POST archive copies.</p></section><section class="section"><h2>Current thesis and presentation technologies</h2><p>The academic presentation engine currently uses Python + ReportLab for PDF and Python + python-pptx for PowerPoint. The thesis manuscript uses LaTeX / XeLaTeX. The literature semantic handler uses Python + JSON with linked citations and evidence checks.</p><p><a href="../technology/index.html">Open the full verified technology and source-code table →</a></p></section></main>'''
    write(out,"how-to/index.html",shell("How to",how,1))
    # Machine-readable stack register: render the actual active source paths, not legacy recommendations.
    tech=load(Path("controls/technology-stack.json"))
    tech_rows="".join(
        '<tr><th scope="row">'+esc(x["output"])+'</th><td><strong>'+esc(x["technology"])+'</strong></td>'
        +'<td><a href="'+esc(REPO_URL+"/blob/main/"+x["implementation"])+'">Implementation source →</a></td>'
        +'<td><a href="'+esc(REPO_URL+"/blob/main/"+x["validation"])+'">Validator / policy →</a></td></tr>'
        for x in tech["categories"]
    )
    tech_body='<main class="wrap hero"><div class="eyebrow">Research infrastructure · current executable technologies</div><h1>Technology and code map</h1>'
    tech_body+='<p class="lead">This page is generated from the versioned machine-readable control register. These are technologies currently implemented and used by the R&D academic systems, not proposed future alternatives.</p>'
    tech_body+='<section class="section"><h2>Outputs and technologies</h2><div class="branch-table-wrap"><table class="branch-table"><thead><tr><th>Output</th><th>Technology</th><th>Code</th><th>Guardrail</th></tr></thead><tbody>'+tech_rows+'</tbody></table></div></section>'
    tech_body+='<section class="section"><h2>Boundaries and checks</h2><ul>'+''.join('<li>'+esc(note)+'</li>' for note in tech["notes"])+'</ul></section>'
    tech_body+='<section class="section"><p><a href="'+esc(REPO_URL+'/blob/main/controls/technology-stack.json')+'">Inspect machine-readable technology register →</a> · <a href="../controls/presentation/index.html">Presentation control tower →</a></p></section></main>'
    write(out,"technology/index.html",shell("Technology and Code",tech_body,1))

    data_dir=out/"data"; data_dir.mkdir()
    for src,name in [(ROOT/"registry/researchers.json","researchers.json"),(ROOT/"registry/branch-registry.json","branch-registry.json"),(ROOT/"registry/websites.json","websites.json"),(ROOT/"registry/debts.json","debts.json"),(ROOT/"controls/repository.control.json","repository-policy.json")]:
        shutil.copy2(src,data_dir/name)
    shutil.copy2(ROOT/"registry/researcher-folder-roles.json",data_dir/"researcher-folder-roles.json")
    shutil.copy2(ROOT/"registry/latex-build-profiles.json",data_dir/"latex-build-profiles.json")
    # Public-safe JP Enterprise wedding microsite, derived from the stable native Google Doc.
    wedding_site=ROOT/"web"/"wedding-damauli"
    if wedding_site.is_dir():
        shutil.copytree(wedding_site,out/"enterprise-documents"/"wedding-damauli",dirs_exist_ok=True)
    build_document_pages(out)
    build_academic_portal(out)
    search_index=render_search(out,researchers,branch_inventory,websites)
    print(f"built {out} researchers={len(researchers)} search_records={len(search_index['entries'])}")

if __name__=="__main__": main()
