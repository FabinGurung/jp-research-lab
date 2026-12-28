"""Two-family front door and academic reading-room hub. Legacy URLs stay intact."""
from pathlib import Path
from site_core import ROOT, REPO_URL, esc, load, shell, write

def build_family_home(researchers, folder_roles):
    hero = (ROOT / "web/living-hero.html").read_text(encoding="utf-8")
    hero = hero.replace("THE LIVING RESEARCH LIBRARY", "JP RESEARCH & DEVELOPMENT")
    hero = hero.replace("Where curiosity <em>takes flight.</em>", "One workspace. <em>Two families.</em>")
    hero = hero.replace(
        "An open home for thoughtful research, structural ideas, and reproducible discoveries. Follow every source, revision and careful step from question to knowledge.",
        "Choose Enterprise Documents for governed business records or Academic Writing for research, theses and scientific work. Source code and permissions remain separate for each family."
    )
    hero = hero.replace('href="thesis-infrastructure/index.html"', 'href="academic-writing/index.html"')
    hero = hero.replace("Explore the research library", "Enter Academic Writing")
    hero = hero.replace('href="researchers/index.html"', 'href="enterprise-documents/index.html"')
    hero = hero.replace("Meet the researchers", "Enter Enterprise Documents")
    hero = hero.replace("@@RESEARCHERS@@", str(len(researchers))).replace("@@ROOTS@@", str(folder_roles["verified_root_count"]))
    hero = hero.replace(
        "A working research collection. Indexing does not imply scientific or university approval.",
        "A code-and-evidence portal. A validated template does not by itself certify a contract, manuscript, or scientific result."
    )
    cards = (
        '<article class="card"><h2>Enterprise Documents</h2><p>Fourteen typed document families, private company branding, '
        'semantic controls, payment validation and explicit approval gates.</p>'
        '<p><a href="enterprise-documents/index.html">Open Enterprise Documents →</a></p></article>'
        '<article class="card"><h2>Academic Writing</h2><p>Researchers, thesis infrastructure, research LaTeX and presentations, '
        'scientific evidence, handovers, history and academic controls.</p>'
        '<p><a href="academic-writing/index.html">Open Academic Writing →</a></p></article>'
    )
    return (
        '<main>' + hero +
        '<section class="wrap section" aria-labelledby="family-choice"><h2 id="family-choice">Choose your document family</h2>'
        '<div class="family-grid">' + cards + '</div></section>'
        '<section class="wrap section"><h2>Document publication Memory Wall</h2><p><a href="memory-wall/index.html">Required writing principles for both families</a></p></section><section class="wrap section"><h2>How this portal works</h2>'
        '<p>Humans state the objective and approve when required. Authorized AI workflows consult versioned controls, '
        'deterministic validators and the owning private source records. Missing evidence produces a HOLD, not an invented answer.</p>'
        '<p><a href="' + esc(REPO_URL + '/blob/main/docs/AI_FIRST_FAMILY_ROUTING_READ_FIRST.md') + '">Read the AI-first execution contract →</a></p>'
        '</section></main>'
    )

def build_academic_portal(out):
    nav = load(Path("registry/academic-family-navigation.v0.1.json"))
    tower = load(Path("controls/academic-writing/tower.json"))
    groups = []
    for number, group in enumerate(nav["groups"], start=1):
        cards = "".join(
            '<article class="card"><h3>' + esc(item["title"]) + '</h3>'
            '<p>' + esc(item["description"]) + '</p>'
            '<p><a href="../' + esc(item["route"]) + '/' + esc(item.get("file", "index.html")) + '">Open ' + esc(item["title"]) + ' →</a></p></article>'
            for item in group["items"]
        )
        groups.append('<section class="section" aria-labelledby="academic-group-' + str(number) + '"><h2 id="academic-group-' + str(number) + '">' + esc(group["group"]) + '</h2>'
                      '<div class="grid">' + cards + '</div><p><a href="#academic-directory">Back to directory ↑</a></p></section>')
    # Public-only navigation: registry slugs and display names already published on researcher pages.
    people = {r["slug"]: r["display_name"] for r in load(Path("registry/researchers.json"))["researchers"]}
    project_groups = []
    seen = set()
    for group in nav["project_groups"]:
        links = []
        for slug in group["researchers"]:
            if slug not in people or slug in seen:
                raise ValueError("Invalid or duplicate researcher in file cabinet: " + slug)
            seen.add(slug)
            links.append('<li><a href="../researchers/' + esc(slug) + '/index.html">' + esc(people[slug]) + '</a></li>')
        project_groups.append('<article class="card"><h3>' + esc(group["group"]) + '</h3><ul>' + "".join(links) + '</ul></article>')
    if seen != set(people):
        raise ValueError("File cabinet does not include every registered researcher")
    directory = ('<nav class="card" id="academic-directory" aria-label="Academic directory"><h2>Find your workspace</h2>'
                 '<p><a href="../index.html">JP Research Lab home</a> · <a href="../enterprise-documents/index.html">Enterprise Documents</a></p>'
                 '<ul><li><a href="#file-cabinet">Research file cabinet — by discipline</a></li>'
                 + "".join('<li><a href="#academic-group-' + str(i) + '">' + esc(g["group"]) + '</a></li>' for i, g in enumerate(nav["groups"], start=1))
                 + '<li><a href="#publication-rules">Document authorship and publication</a></li></ul>'
                 '<h3>Researcher index — A–Z</h3><ul>'
                 + "".join('<li><a href="../researchers/' + esc(slug) + '/index.html">' + esc(name) + '</a></li>' for slug, name in sorted(people.items(), key=lambda pair: pair[1].casefold()))
                 + '</ul></nav>')
    cabinet = ('<section class="section" aria-labelledby="file-cabinet"><h2 id="file-cabinet">Research file cabinet</h2>'
               '<p>Choose a researcher by discipline. Each workspace separates discussion, LaTeX, presentations, evidence and version history. '
               'Private Drive files remain accessible only through their existing permissions; the portal is not the storage authority.</p>'
               '<div class="grid">' + "".join(project_groups) + '</div><p><a href="#academic-directory">Back to directory ↑</a></p></section>')
    body = (
        '<main class="wrap hero"><div class="eyebrow">Academic Writing · Family Hub</div>'
        '<h1>Research, theses and academic controls</h1>'
        '<p class="lead">The parent workspace for every research-related page: researcher workspaces, thesis folder roles, '
        'manuscripts, presentations, science QA, academic history and supporting demonstrations.</p>'
        '<div class="notice"><strong>Preserved links:</strong> existing researcher and research URLs still work. '
        'Existing researcher URLs and active source locations are preserved; historical and unresolved intake is handled by the authorized Drive cabinet.</div>'
        '<p><a href="control-tower/index.html">Open the separate Academic Family Control Tower →</a></p>'
        + directory + cabinet + "".join(groups) + '</main>'
    )
    body=body.replace("</main>", '<section class="section"><h2 id="publication-rules">Document authorship and publication</h2><p><a href="../memory-wall/index.html">Read the shared Memory Wall</a></p></section></main>')
    write(out, "academic-writing/index.html", shell("Academic Writing", body, 1))
    publication=load(Path("controls/document-publication.policy.json"))
    rule_items="".join("<li>"+esc(rule)+"</li>" for rule in publication["rules"])
    memory=('<main class="wrap hero"><h1>Memory Wall — document authorship and publication</h1><p class="lead">'+esc(publication["principle"])+'</p><p>'+esc(publication["enterprise_equivalent"])+'</p><section class="section"><h2>Every new or revised document</h2><ol>'+rule_items+'</ol><p><a href="'+esc(publication["shared_drive_guide"])+'">Shared Google Drive guide</a> · <a href="'+esc(REPO_URL+"/blob/main/controls/document-publication.policy.json")+'">Machine-readable policy</a></p></section></main>')
    nabin_current = load(Path("researchers/nabin-bista/latex/versions/CURRENT.json"))
    nabin_milestone = nabin_current.get("milestone")
    if nabin_milestone:
        release_link = (' · <a href="' + esc(nabin_milestone["release_url"]) + '">Verified annotated Release</a>') if nabin_milestone.get("release_url") else ""
        memory = memory.replace("</main>", '<section class="section"><h2>Nabin Bista — black-book thesis milestone</h2><p>' + esc(nabin_current["latex_current_working_release"]) + ' is the verified current working thesis. Annotated milestone status: ' + esc(nabin_milestone["state"]) + '.</p><p><a href="../researchers/nabin-bista/index.html">Researcher CURRENT and release evidence →</a>' + release_link + '</p><p>Preserve the exact accepted commit, stable Drive IDs and scientific approval boundaries. Journal manuscript source and sequence are independent.</p></section></main>')
    write(out, publication["website_route"], shell("Document publication Memory Wall", memory, 1))
    guide = load(Path("controls/latex/tower.json"))["mandatory_prebuild_20261127"]
    items = "".join("<li>" + esc(rule) + "</li>" for rule in guide["rules"])
    guide_body = ('<main class="wrap hero"><div class="eyebrow">Academic Writing</div>'
                  '<h1>Thesis writing and production guide</h1>'
                  '<p class="lead">Before every thesis build, for every researcher.</p>'
                  '<section class="section"><h2>Required practice</h2><ol>' + items + '</ol>'
                  '<p><a href="' + esc(guide["shared_drive_read_first"]) + '">Read the shared Google Drive guide</a></p></section>'
                  '<p><a href="../index.html">Academic Writing</a></p></main>')
    write(out, guide["public_route"], shell("Thesis writing and production guide", guide_body, 2))
    children = "".join(
        '<article class="card"><h3>' + esc(c["id"].replace("_", " ").title()) + '</h3>'
        '<p>' + esc(c["role"]) + '</p><p><a href="' + esc(REPO_URL + '/blob/main/' + c["canonical_control"]) +
        '">Read canonical control →</a></p></article>'
        for c in tower["children"]
    )
    tower_body=(
        '<main class="wrap hero"><div class="eyebrow">Academic Family · Control Tower</div>'
        '<h1>Academic Writing Control Tower</h1>'
        '<p class="lead">A family router over existing canonical scientific controls. It is not a second thesis style '
        'tower and it cannot approve unsupported research claims.</p>'
        '<section class="section"><h2>Independent academic control modules</h2>'
        '<div class="grid">' + children + '</div></section>'
        '<section class="section"><h2>Authority boundaries</h2>'
        '<p>Academic proof, institutional approval and manuscript correctness require verified sources and domain review. '
        'Enterprise client-contract semantics remain separate.</p>'
        '<p><a href="' + esc(REPO_URL + '/blob/main/controls/academic-writing/tower.json') +
        '">Read machine-readable academic family control →</a></p></section></main>'
    )
    tower_body=tower_body.replace("</main>", '<p><a href="../../memory-wall/index.html">Document publication Memory Wall</a></p></main>')
    write(out, "academic-writing/control-tower/index.html", shell("Academic Family Control", tower_body, 2))
    # Expose the public-safe routing map without adding a second source authority.
    write(out, "data/family-router.json",
          (ROOT / "controls/family-router.v0.1.json").read_text(encoding="utf-8"))
