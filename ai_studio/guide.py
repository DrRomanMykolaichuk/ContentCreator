"""Print instructor-only notes from the same revision used to build the SCORM package."""

from html import escape


def guide(browser, job, tests):
    c = job["course"]
    concept = job["selected"]
    review = job["review"]

    def tr(uk, en):
        return uk if c["lang"] == "uk" else en

    def e(value):
        return escape(str(value))

    labels = dict(
        facts=tr("Факти", "Facts"),
        alignment=tr("Відповідність меті", "Alignment"),
        feedback=tr("Пояснення", "Feedback"),
    )
    notes = "".join(
        f"<article><strong>{labels[k]} · {e(v['verdict'])} · #{e(v['lesson'])} · {e(v['ref'])}</strong>"
        f"<p>{e(v['finding'])}</p><small>{e(v['excerpt'])}</small></article>"
        for k, v in review.get("specialists", {}).items()
    )
    if review.get("resolution"):
        heading = tr("Обґрунтування викладача", "Instructor rationale")
        notes += f"<article><strong>{heading}</strong><p>{e(review['resolution']['reason'])}</p></article>"
    minutes = 0
    route = []
    for l in c["lessons"]:
        end = minutes + l["minutes"]
        route.append(
            f"<tr><td>{minutes:02d}–{end:02d}</td><td>{e(l['code'])}</td><td>{e(l['title'])}</td><td>{tr('Залік', 'Graded') if l['mode'] == 'score' else tr('Практика', 'Practice')}</td></tr>"
        )
        minutes = end
    cases = ""
    for q in review["studio"]["keysForReview"]:
        cases += f"<article><h3>{e(q['id'].rstrip(' ·'))}</h3><p>{e(q['prompt'])}</p><strong>{e(q['key'])}</strong><p>{e(q['feedback'])}</p></article>"
    if not cases:
        cases = (
            "<p>"
            + tr(
                "Перевірте роботу окремо за критерієм нижче. LMS фіксує лише завершення.",
                "Assess the submitted work separately using the criterion below. The LMS records completion only.",
            )
            + "</p><strong>"
            + e(concept["proof"])
            + "</strong>"
        )
    else:
        cases = (
            "<p>"
            + tr(
                "Для заліку потрібні обидва рішення. Пояснення перегляньте окремо.",
                "Both decisions are required. Review written explanations separately.",
            )
            + "</p>"
            + cases
        )
    if job.get("plan", {}).get("track") == "research":
        from .research import inputs

        _, trials = inputs(job["brief"])
        cases += "<h3>" + tr("Контрольні результати", "Reference results") + "</h3>"
        cases += "<table><tr><th>S</th><th>r</th><th>t</th><th>S − rt</th><th>max(0, S − rt)</th></tr>"
        for stock, rate, duration in trials:
            raw = stock - rate * duration
            cases += f"<tr><td>{stock}</td><td>{rate}</td><td>{duration}</td><td>{raw}</td><td>{max(0,raw)}</td></tr>"
        cases += (
            "</table><p>"
            + tr(
                "Попросіть показати пробу, на якій модуль різниці дає хибний запас. Зіставте її з CSV та MyResearchLab.md. Розрізняйте симуляцію та зовнішній запуск.",
                "Ask which trial turns an absolute difference into phantom stock. Check the CSV and MyResearchLab.md. Distinguish simulation from external execution.",
            )
            + "</p>"
        )
    top = "ContentCreator　 /　" + tr("Матеріали викладача", "Instructor notes")
    audit = " · ".join(
        x["status"] + (" " + x["score"] + "%" if x["score"] else "")
        for x in tests["emulator"]
    )
    html = f"""<!DOCTYPE html><html lang="{c["lang"]}"><meta charset="utf-8"><style>
    @page{{size:A4;margin:19mm 18mm}}body{{font:11pt/1.45 Arial,sans-serif;color:#22373a;overflow-wrap:anywhere;margin:0}}
    header,h3,strong{{color:#116553}}header{{font-size:10pt;letter-spacing:1px;font-weight:bold;border-top:4px solid;padding:12px 0}}
    h1{{font-size:22pt;line-height:1.15;margin:.4em 0}}h2{{font-size:14pt;margin:18pt 0 6pt}}
    h3,p{{margin:6pt 0}}p{{white-space:pre-line}}aside{{padding:12pt;background:#e9f4ef;margin:12pt 0}}
    section{{break-before:page}}article,tr{{break-inside:avoid}}article{{border-top:1px solid #b3c7bd;margin-top:14pt;padding-top:6pt}}
    table{{border-collapse:collapse;width:100%}}td{{border-top:1px solid #d0dbd6;padding:7px;font-size:10.5pt}}
    td:first-child,td:last-child{{white-space:nowrap}}td:nth-child(2){{white-space:nowrap;color:#116553;font-weight:bold}}
    </style><header>{top}　 /　{minutes} {tr("хв", "min")}</header><h1>{e(c["title"])}</h1>
    <p>{e(c["audience"])}</p><aside>{e(concept["hook"])}</aside>
    <h2>{tr("Результат навчання", "Learning outcome")}</h2><p>{e(c["goal"])}</p>
    <h2>{tr("Доказ виконання", "Evidence")}</h2><p>{e(concept["proof"])}</p>
    <h2>{tr("План заняття", "Lesson plan")}</h2><table>{"".join(route)}</table>
    <section><header>{top}　 /　{tr("Ключі", "Answer key")}</header><h1>{tr("Оцінювання", "Assessment")}</h1>{cases}
    <h2>{tr("Рекомендація рецензента ШІ", "AI reviewer suggestion")}</h2><p>{e(review["critic"]["advice"])}</p>{notes}
    <aside><strong>SCORM 1.2　 /　{tr("Емулятор LMS", "LMS emulator")}</strong><p>{e(audit)}</p>
    {tr("Перед заняттям перевірте бал і повторний вхід у вашій LMS.", "Check scoring and re-entry in your target LMS before delivery.")}</aside></section></html>"""
    page = browser.new_page()
    try:
        page.set_content(html)
        return page.pdf(format="A4", prefer_css_page_size=True, print_background=True)
    finally:
        page.close()
