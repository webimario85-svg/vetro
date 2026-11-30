"""Explicit browser QA against a local panel. Publish changes only with --action publish."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
p=argparse.ArgumentParser();p.add_argument("--action",choices=("inspect","publish","restore"),required=True);p.add_argument("--chrome",required=True);p.add_argument("--screenshot",type=Path);a=p.parse_args()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=a.chrome,headless=True)
    page=browser.new_page(viewport={"width":1280,"height":1000})
    errors=[];page.on("pageerror",lambda error:errors.append(str(error)))
    page.on("dialog",lambda dialog:dialog.accept())
    page.goto("http://127.0.0.1:18768/",wait_until="domcontentloaded")
    expect(page.locator("#rows .line")).to_have_count(8,timeout=15000)
    if a.action=="publish":
        expect(page.locator("#revision")).to_have_text("Grade original do aplicativo")
        end=page.get_by_role("textbox",name="Fim da faixa 1",exact=True);end.fill("05:50");end.press("Tab")
        page.get_by_role("button",name="Publicar na TV").click()
        expect(page.locator("#status")).to_contain_text("Publicada e conferida na TV",timeout=25000)
        expect(page.locator("#active")).to_contain_text("00:00 – 05:50")
    elif a.action=="restore":
        page.locator("#history").select_option("default")
        page.get_by_role("button",name="Restaurar versão").click()
        expect(page.locator("#status")).to_contain_text("Grade restaurada e conferida",timeout=25000)
        expect(page.locator("#revision")).to_have_text("Grade original do aplicativo")
        expect(page.locator("#active")).to_contain_text("00:00 – 06:00")
        end=page.get_by_role("textbox",name="Fim da faixa 1",exact=True);end.fill("06:00");end.press("Tab")
        page.get_by_role("button",name="Salvar rascunho").click()
        expect(page.locator("#status")).to_contain_text("Rascunho salvo")
    if a.screenshot:page.screenshot(path=str(a.screenshot),full_page=True)
    if errors:raise AssertionError(errors)
    print("BROWSER QA PASS:",a.action)
    browser.close()
