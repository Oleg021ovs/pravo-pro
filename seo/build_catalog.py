#!/usr/bin/env python3
"""Build a static, non-indexable preview catalog from the public product data."""
from pathlib import Path
import json
from html import escape
from xml.etree.ElementTree import Element,SubElement,indent,tostring

ROOT=Path(__file__).resolve().parent.parent
SITE="https://pravoblank.ru"
NAME="Право PRO"
CATS={"auto":"Авто и ГИБДД","court":"Суды и взыскание","bankruptcy":"Банкротство","insurance":"Страхование","consumer":"Защита потребителей","labor":"Работа","family":"Семья"}
CATALOG=json.loads((ROOT/'seo/catalog.json').read_text(encoding='utf-8'))
# The public bundle uses different internal codes for some categories.
CATS.update({"work":"Работа","employment":"Работа"})
STATUS="Демонстрационная версия. Комплекты проходят проверку; продажа, оплата и выдача файлов пока не доступны."
def esc(x):return escape(str(x),quote=True)
def write(path,content):
    p=ROOT/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(content,encoding='utf-8')
def count_label(p):return f'{p["fileCount"]} '+('файла' if p['fileCount']==4 else 'файлов')
def path_for(p):return f"/documents/{p['id']}/"
def schema(title,description,path,items=None):
    nodes=[{"@type":"WebSite","@id":SITE+"/#website","url":SITE+"/","name":NAME,"inLanguage":"ru"},
           {"@type":"CollectionPage" if items is not None else "WebPage","@id":SITE+path+"#page","url":SITE+path,"name":title,"description":description,"isPartOf":{"@id":SITE+"/#website"},"inLanguage":"ru"}]
    if items is not None:
        nodes[1]["mainEntity"]={"@type":"ItemList","itemListElement":[{"@type":"ListItem","position":i+1,"name":p["title"],"url":SITE+path_for(p)} for i,p in enumerate(items)]}
    if path.startswith('/documents/') and path!='/documents/':
        nodes.append({"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":NAME,"item":SITE+"/"},{"@type":"ListItem","position":2,"name":"Каталог документов","item":SITE+"/documents/"},{"@type":"ListItem","position":3,"name":title,"item":SITE+path}]})
    return '<script type="application/ld+json">'+json.dumps({"@context":"https://schema.org","@graph":nodes},ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+'</script>'
def head(title,description,path,items=None):
    fulltitle=f"{title} | {NAME}" if path!='/' else title
    return f'''<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#122638">
<meta name="robots" content="noindex,nofollow">
<title>{esc(fulltitle)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(SITE+path)}">
<meta property="og:type" content="website">
<meta property="og:locale" content="ru_RU">
<meta property="og:site_name" content="{NAME}">
<meta property="og:title" content="{esc(fulltitle)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(SITE+path)}">
<meta name="twitter:card" content="summary">
{schema(title,description,path,items)}
<link rel="stylesheet" href="/seo/catalog.css">'''
def page(title,description,path,body,items=None):
    return f'''<!doctype html>
<html lang="ru"><head>
{head(title,description,path,items)}
</head><body class="pp-static">
<header class="pp-top"><div class="pp-wrap"><a class="pp-brand" href="/">ПРАВО<span>PRO</span></a><nav aria-label="Навигация"><a href="/">Главная</a><a href="/documents/">Каталог документов</a></nav></div></header>
<main class="pp-wrap">{body}</main>
<footer class="pp-bottom"><div class="pp-wrap"><p>Право PRO · Демонстрационная витрина ART VISION</p><p>Не государственный сервис. Документы для самостоятельного заполнения.</p><a href="/">Главная страница</a></div></footer>
</body></html>'''
def build():
    assert len(CATALOG)==20 and len({p['id'] for p in CATALOG})==20
    assert all(p['saleEnabled'] is False for p in CATALOG)
    for p in CATALOG:
        print(p['category'],p['id']) if p['category'] not in CATS else None
    home_desc="Каталог проектов юридических документов для самостоятельного заполнения: авто, суд, банкротство, страхование, работа, семья и защита потребителей. Оплата пока отключена."
    title="Право PRO — каталог юридических документов"
    # Preserve the built React app and CSS byte for byte; only its HTML shell changes.
    home = f'''<!doctype html>
<html lang="ru"><head>
{head(title,home_desc,'/')}
<script type="module" crossorigin src="./assets/index-CCAjvHts.js"></script>
<link rel="stylesheet" crossorigin href="./assets/index-D8NlhMjq.css">
</head><body>
<div id="root"><main class="pp-wrap pp-fallback"><h1>{title}</h1><p>{esc(home_desc)}</p><p>{STATUS}</p><p><a href="/documents/">Открыть текстовый каталог из 20 комплектов</a></p></main></div>
<aside class="pp-text-nav"><a href="/documents/">Текстовый каталог документов</a><span>20 проектов комплектов · состав и условия</span></aside>
</body></html>'''
    write("index.html",home)
    sections=[]
    for category in dict.fromkeys(p["category"] for p in CATALOG):
        items=[p for p in CATALOG if p["category"]==category]
        cards="".join(f'''<article class="pp-card"><h3><a href="{path_for(p)}">{esc(p['title'])}</a></h3><p>{esc(p['description'])}</p><p class="pp-muted">DOCX + PDF · {count_label(p)}</p></article>''' for p in items)
        sections.append(f'<section class="pp-group"><h2>{esc(CATS[category])}</h2><div class="pp-grid">{cards}</div></section>')
    intro=f'''<p class="pp-crumb"><a href="/">Главная</a> / Каталог</p><h1>Каталог юридических документов</h1><p class="pp-lead">20 проектов комплектов Word и PDF с памятками для самостоятельного заполнения.</p><p class="pp-notice">{STATUS}</p>'''
    write("documents/index.html",page("Каталог юридических документов","20 проектов комплектов Word и PDF: состав, границы применимости, бесплатные альтернативы при наличии. Продажи пока отключены.","/documents/",intro+"".join(sections),CATALOG))
    for p in CATALOG:
        related=[x for x in CATALOG if x["category"]==p["category"] and x["id"]!=p["id"]][:3]
        files="".join(f'<li>{esc(x)} — Word и PDF</li>' for x in p["files"])
        free=""
        if p["freeForms"]:
            links="".join(f'<li><a href="{esc(x["url"])}">{esc(x["title"])}</a></li>' for x in p["freeForms"])
            free=f'<section class="pp-card"><h2>Бесплатные альтернативы</h2><p>Ссылки из текущего каталога. Перед использованием проверьте актуальность формы и требования ведомства.</p><ul>{links}</ul></section>'
        else:
            free='<section class="pp-card"><h2>Бесплатные альтернативы</h2><p>До покупки стоит проверить бесплатные образцы и официальные источники по вашей ситуации. Не оплачивайте комплект, если вам достаточно доступного бесплатного документа.</p></section>'
        rel="".join(f'<li><a href="{path_for(x)}">{esc(x["title"])}</a></li>' for x in related)
        content=f'''<p class="pp-crumb"><a href="/">Главная</a> / <a href="/documents/">Каталог</a> / {esc(CATS[p["category"]])}</p>
<h1>{esc(p["title"])}</h1><p class="pp-lead">{esc(p["description"])}</p><p class="pp-notice">{STATUS}</p>
<div class="pp-detail"><section class="pp-card"><h2>Состав проекта комплекта</h2><ul>{files}</ul><p class="pp-muted">Всего {count_label(p)}. Предварительный состав; перед запуском будет проведена приёмка.</p></section>
<section class="pp-card"><h2>Условия использования</h2><p>{esc(p["notice"])}</p><p>Документы предполагают самостоятельное заполнение. Сервис не запрашивает паспортные данные на этой странице и не гарантирует юридический результат.</p></section>
{free}
<section class="pp-card"><h2>Когда можно будет получить комплект?</h2><p>После юридической и технической проверки материалов и подключения оплаты. Пока файлы не продаются и не выдаются.</p><a class="pp-button" href="/">Вернуться в интерактивный каталог</a></section></div>
{f'<section class="pp-related"><h2>Другие документы раздела</h2><ul>{rel}</ul></section>' if rel else ''}'''
        desc=p["description"]+" Проект комплекта DOCX и PDF; пока недоступен для покупки."
        write(path_for(p).strip('/')+"/index.html",page(p["title"],desc,path_for(p),content))
    write("robots.txt","User-agent: *\nAllow: /\n\n# Индексация отключена метатегом noindex. Sitemap не объявляется до запуска.\n")
    llms=["# Право PRO","> Каталог проектов юридических документов для самостоятельного заполнения. Демонстрационная витрина; продажа, оплата и выдача отключены.","","## Публичные страницы (описания проектов)","- [Главная](https://pravoblank.ru/): интерактивная демонстрация.","- [Текстовый каталог](https://pravoblank.ru/documents/): состав проектов комплектов."]
    llms += [f"- [{p['title']}]({SITE+path_for(p)}): проект, недоступен для покупки." for p in CATALOG]
    llms += ["","Право PRO не является государственным сервисом. Этот навигационный файл не подтверждает качество документов, не содержит самих платных файлов и не является гарантией отображения ресурса в ответах ИИ."]
    write("llms.txt","\n".join(llms)+"\n")
    # Not an active sitemap: contains candidate URLs only and is deliberately not announced in robots.txt.
    sitemap=Element("urlset",{"xmlns":"http://www.sitemaps.org/schemas/sitemap/0.9"})
    for path in ["/","/documents/"]+[path_for(p) for p in CATALOG]:
        SubElement(SubElement(sitemap,"url"),"loc").text=SITE+path
    indent(sitemap,space="  ")
    write("seo/sitemap-candidate.xml",'<?xml version="1.0" encoding="UTF-8"?>\n'+tostring(sitemap,encoding="unicode")+"\n")
if __name__=="__main__":build()
