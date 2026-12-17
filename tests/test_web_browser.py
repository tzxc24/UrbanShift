"""Reproducible browser acceptance run. Start the server first, then run this file."""
from __future__ import annotations

from argparse import ArgumentParser
import csv
from datetime import datetime, timezone
import io
import json
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


def verify(url, out):
    from playwright.sync_api import sync_playwright, expect, Error

    origin = urlsplit(url).netloc
    if urlsplit(url).hostname not in ("127.0.0.1", "localhost"):
        raise ValueError("The test is for the local server only.")
    external, errors, runs, passed = [], [], [], []
    if out:
        out.mkdir(exist_ok=True, parents=True)

    with sync_playwright() as playwright:
        for channel in ("chrome", "msedge", None):
            try:
                browser = playwright.chromium.launch(channel=channel, headless=True)
                break
            except Error:
                if not channel:
                    raise
        ctx = browser.new_context(viewport={"width": 1600, "height": 950}, accept_downloads=True)

        def offline(route):
            if urlsplit(route.request.url).netloc == origin:
                route.continue_()
            else:
                external.append(route.request.url)
                route.abort()

        ctx.route("**/*", offline)
        pg = ctx.new_page()
        pg.set_default_timeout(15000)
        pg.on("pageerror", lambda exc: errors.append(str(exc)))
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        loc = pg.locator

        def page(key):
            loc('nav a[href="#' + key + '"]').click()
            expect(loc("nav .active")).to_have_attribute("href", "#" + key)

        def snap(key):
            pg.mouse.move(2, 2)
            pg.wait_for_timeout(140)
            if out:
                pg.screenshot(path=out / f"{key}.png")

        def ok(name):
            assert not errors, errors
            print("PASS", name, flush=True)
            passed.append(name)

        def file(selector):
            with pg.expect_download() as download:
                loc(selector).first.click()
            assert not download.value.failure()
            return download.value.path().read_bytes()

        def execute(selector, keys):
            with pg.expect_response("**/api/run", timeout=60000) as listener:
                loc(selector).click()
            response = listener.value
            assert response.status == 200, response.text()
            result = response.json()
            assert all(result["parameters"][k] == v for k, v in keys.items())
            runs.append({"params": result["parameters"], "scores": [
                {"algorithm": run["algorithm"], **run["metrics"]} for run in result["results"]]})
            return result

        pg.goto(url)
        expect(loc(".hero-number")).to_be_visible()
        snap("overview")
        n = int(loc(".hero-number").inner_text().splitlines()[-1].replace(",", ""))
        assert n > 0
        loc(".map-credit").click()
        expect(loc("#about")).to_contain_text("City of Chicago")
        loc("#about button").click()
        assert b"cluster_id" in file('a[href$="hotspots.csv"]')
        # A platform number is a display rank. The third row has cluster ID 1.
        loc('.rank-list button[data-id="2"]').click()
        expect(loc("#inspect")).to_have_attribute("href", "/inspection?region=3")
        with ctx.expect_page() as opened:
            loc("#inspect").click()
        review = opened.value
        review.on("pageerror", lambda exc: errors.append(str(exc)))
        expect(review.locator("#heading")).to_contain_text("3 号区域 1,674 起")
        expect(review.locator("#order")).to_have_value("ir")
        expect(review.locator("#ranking tbody tr").first).to_have_attribute("data-id", "3")
        review.locator('[data-r="1"]').click()
        expect(review.locator("#heading")).to_contain_text("1 号区域 1,889 起")
        review.locator('[data-filter="one"]').click()
        expect(review.locator("#heading")).to_contain_text("1 号区域 188 起")
        review.close()
        loc("#fit").click()
        ok("本地数据、地图署名、免责声明、热点 CSV、选中区域与排查地图联动")
        loc("#plus").click()
        canvas = loc("#city canvas")
        canvas.hover()
        pg.mouse.wheel(0, -220)
        pg.mouse.down()
        pg.mouse.move(890, 520, steps=4)
        pg.mouse.up()
        loc("#fit").click()
        loc("#expand").click()
        expect(loc(".dock.left")).not_to_be_visible()
        loc("#expand").click()
        for layer in ["scatter", "clusters", "centers", "pillars", "heat"]:
            loc('[data-layer="' + layer + '"]').click()
            expect(loc(".map-switch .on")).to_have_attribute("data-layer", layer)
            if layer == "pillars":
                snap("pillars")
                loc(".angle input").press("ArrowRight")
                expect(loc(".angle output")).to_have_text("25°")
                loc("#plus").click()
            if layer == "clusters":
                snap("clusters")
        png = file("#png")
        assert png[:4] == b"\x89PNG" and int.from_bytes(png[16:20], "big") >= 2400
        loc('.rank-list button[data-id="1"]').click()
        expect(loc(".hot-name")).to_contain_text("#02")
        loc("#city canvas").click(position={"x": 800, "y": 437})
        expect(loc(".hot-name")).to_contain_text("#02")
        snap("roads")
        ok("五种图层、缩放、平移、聚焦、地图选点、三维旋转、高清 PNG")
        page("lab")
        expect(loc("#steps-info")).to_contain_text("待启动")
        loc("#step").click()
        expect(loc("#steps-info .stat").first).to_contain_text("1")
        for _ in range(3):
            loc("#step").click()
        snap("lab")
        loc("#play").click()
        expect(loc("#play")).to_contain_text("暂停")
        pg.wait_for_timeout(250)
        loc("#play").click()
        loc("#reset").click()
        loc("#h").press("ArrowRight")
        expect(loc(".range output")).to_have_text("525 m")
        loc("#source").select_option("gaussian")
        loc("#speed").select_option("225")
        loc("#play").click()
        expect(loc("#steps-info")).to_contain_text("已收敛", timeout=8000)
        snap("gaussian")
        loc("#iteration").click(position={"x": 540, "y": 270})
        expect(loc("#seed")).to_have_value("custom")
        ok("真实单步、播放暂停、重置、带宽变化、人工验证收敛与自选起点")
        page("parameters")
        expect(loc("#run-title")).to_contain_text("全年模型")
        snap("parameters")
        loc("#n").fill("2500")
        loc("#iterations").fill("24")
        loc("#tol").fill("0.75")
        loc("#workers").select_option("2")
        loc("#grid").select_option("0")
        p = dict(n=2500, max_iter=24, tol=.75, workers=2, grid=False, bandwidth=500)
        res = execute("#run", p)
        expect(loc("#run-title")).to_contain_text("2,500")
        assert len(file("#labels").splitlines()) == p["n"] + 1
        assert len(file("#export-centers").splitlines()) == len(res["results"][0]["centers"]) + 1
        execute("#bandwidth-plot button:nth-child(5)", {**p, "bandwidth": 750})
        expect(loc("#run-title")).to_contain_text("750 m")
        ok("逐点种子、线程、迭代、带宽、阈值后端重算与 CSV 导出")
        page("compare")
        expect(loc(".mini-map canvas")).to_have_count(3)
        snap("compare")
        for key, value in {"n": 3200, "bw": 650, "k": 55, "eps": 210, "minpts": 4}.items():
            loc("#" + key).fill(str(value))
        res = execute("#compare", dict(comparison=True,n=3200,bandwidth=650,k=55,eps=210,min_samples=4))
        assert len(res["results"]) == 3
        expect(loc("#comparison-head")).to_contain_text("3,200")
        expect(loc("#scores tbody tr").nth(1).locator("td").nth(1)).to_have_text("55")
        assert len(file("#labels").splitlines()) == 3201
        loc("#restore").click()
        expect(loc("#comparison-head")).to_contain_text("全年模型")
        ok("三算法同屏对比、参数调整、后端重算、标签与恢复全年结果")
        page("timeline")
        expect(loc("#numbers .stat").first).to_contain_text(f"{n:,}")
        snap("timeline")
        loc("#year").select_option("2025")
        loc("#month").select_option("2")
        loc("#weekend").select_option("1")
        loc("#hour").select_option("14")
        loc("#weather").select_option(label="晴朗")
        csv_bytes = file("#filtered")
        selected = list(csv.DictReader(io.StringIO(csv_bytes.decode("utf-8-sig"))))
        assert selected and all(row["is_weekend"]=="1" and row["hour"]=="14" and row["month"]=="2"
                                and row["weather"]=="CLEAR" for row in selected)
        expect(loc("#numbers .stat").first).to_contain_text(f"{len(selected):,}")
        loc("#clear").click()
        loc("#auto").click()
        expect(loc("#period")).to_contain_text("2 月")
        loc("#auto").click()
        loc("#interval").select_option("hour")
        loc("#auto").click()
        expect(loc("#period")).to_contain_text("01 时")
        loc("#auto").click()
        loc("#rewind").click()
        expect(loc("#numbers .stat").first).to_contain_text(f"{n:,}")
        ok("年、月、小时、周末、天气联合筛选与结果核对、逐月及逐时播放")
        page("bench")
        expect(loc("#perf-table")).to_contain_text("V2")
        snap("bench")
        loc("#size").select_option("5000")
        loc("#version").select_option("V2")
        expect(loc("#perf-table tbody tr")).to_have_count(4)
        assert b"speedup" in file('a[href$="performance.csv"]')
        assert file('a[href$="inspection.csv"]') == (ROOT / "output/排查候选清单.csv").read_bytes()
        assert len(file("#history").splitlines()) >= 6
        if loc('a[href$=".png"]').count():
            assert file('a[href$=".png"]')[:4] == b"\x89PNG"
        ok("性能与版本筛选、历史实验、结果下载")
        pg.set_viewport_size({"width": 1366, "height": 720})
        page("overview")
        expect(loc(".hero-number")).to_be_visible()
        assert loc("main").evaluate("el=>el.scrollWidth===el.clientWidth&&el.scrollHeight===el.clientHeight")
        loc("#monthly button").nth(3).click()
        expect(loc("#month")).to_have_value("4")
        assert not external, external
        ok("1366×720 投屏布局、图表联动与无外部请求")
        if out:
            (out / "browser_checks.json").write_text(json.dumps({
                "tested_utc": datetime.now(timezone.utc).isoformat(), "browser": browser.version,
                "channel": channel, "n": n, "checks": passed, "blocked_external": external,
                "errors": errors, "runs": runs}, ensure_ascii=False, indent=2), encoding="utf-8")
        browser.close()


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("url", nargs="?", default="http://127.0.0.1:8632")
    parser.add_argument("--record", action="store_true", help="Write screenshots and check log")
    args = parser.parse_args()
    verify(args.url, ROOT / "output/playwright" if args.record else None)
