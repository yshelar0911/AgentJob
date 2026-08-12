from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote, urljoin

from playwright.async_api import Page, TimeoutError as PlaywrightTimeoutError, async_playwright


@dataclass(slots=True)
class ApplicationResult:
    status: str
    reason: str = ""
    screenshot: str = ""


class NaukriAdapter:
    BASE = "https://www.naukri.com/"
    LOGIN_URL = "https://www.naukri.com/nlogin/login"

    def __init__(self, headless: bool = False, storage_dir: str | Path = "./data/browser"):
        self.headless = headless
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.state_file = self.storage_dir / "naukri_state.json"
        self.pw = None
        self.browser = None
        self.context = None
        self.page: Page | None = None

    async def open(self) -> None:
        self.pw = await async_playwright().start()
        self.browser = await self.pw.chromium.launch(headless=self.headless)
        if self.state_file.exists():
            self.context = await self.browser.new_context(storage_state=str(self.state_file))
        else:
            self.context = await self.browser.new_context()
        self.page = await self.context.new_page()
        self.page.set_default_timeout(12000)

    async def save_login_state(self) -> None:
        if self.context is None:
            raise RuntimeError("Naukri adapter is not open")
        await self.context.storage_state(path=str(self.state_file))

    async def close(self) -> None:
        if self.context is not None:
            await self.context.close()
        if self.browser is not None:
            await self.browser.close()
        if self.pw is not None:
            await self.pw.stop()
        self.context = self.browser = self.pw = None
        self.page = None

    async def interactive_login(self) -> None:
        if self.page is None:
            raise RuntimeError("Naukri adapter is not open")
        await self.page.goto(self.LOGIN_URL, wait_until="domcontentloaded", timeout=30000)
        print("\nNaukri login window is open.")
        print("Complete login yourself, including CAPTCHA/OTP/MFA if requested.")
        input("When you are fully logged in, return here and press ENTER... ")
        await self.save_login_state()
        print(f"Login session saved to: {self.state_file}")

    @staticmethod
    def search_url(keyword: str, location: str) -> str:
        keyword_slug = re.sub(r"\s+", "-", keyword.strip().lower())
        location_slug = re.sub(r"\s+", "-", location.strip().lower())
        return f"https://www.naukri.com/{quote(keyword_slug)}-jobs-in-{quote(location_slug)}"

    @staticmethod
    def external_id(company: str, title: str, url: str) -> str:
        return hashlib.sha256(f"{company}|{title}|{url}".encode("utf-8")).hexdigest()

    async def search_jobs(self, keyword: str, location: str, pages: int = 1) -> list[dict[str, Any]]:
        if self.page is None:
            raise RuntimeError("Naukri adapter is not open")

        jobs: list[dict[str, Any]] = []
        seen: set[str] = set()

        for page_no in range(1, pages + 1):
            url = self.search_url(keyword, location)
            if page_no > 1:
                url += f"?pageNo={page_no}"

            try:
                await self.page.goto(url, wait_until="domcontentloaded", timeout=30000)
                await self.page.wait_for_timeout(1500)
            except Exception as exc:
                print(f"Search navigation failed for {keyword}/{location}: {exc}")
                continue

            cards = self.page.locator(
                "article.jobTuple, div.srp-jobtuple-wrapper, div.jobTuple, article"
            )
            count = await cards.count()

            for index in range(count):
                card = cards.nth(index)
                job = await self._extract_card(card, location)
                if job is None:
                    continue
                if job["external_id"] in seen:
                    continue
                seen.add(job["external_id"])
                jobs.append(job)

            if count == 0:
                await self._fallback_anchor_extraction(location, jobs, seen)

        return jobs

    async def _extract_card(self, card, fallback_location: str) -> dict[str, Any] | None:
        title = await self._first_text(card, ["a.title", "a[href*='job-listings']", "a"])
        href = await self._first_href(card, ["a.title", "a[href*='job-listings']", "a[href]"])
        company = await self._first_text(card, ["a.comp-name", "span.comp-name", ".comp-name"])
        location = await self._first_text(card, ["span.locWdth", ".locWdth", ".location"])
        description = await self._first_text(card, [".job-desc", ".job-desc-line", ".job-description"])
        full_text = (await card.inner_text()).strip()

        if not title or not href or "job-listings" not in href.lower():
            return None

        if not company:
            lines = [line.strip() for line in full_text.splitlines() if line.strip()]
            company = lines[1] if len(lines) > 1 else ""
        if not location:
            location = fallback_location
        if not description:
            description = full_text

        return self._job_dict(company, title, location, href, description)

    async def _fallback_anchor_extraction(
        self, location: str, jobs: list[dict[str, Any]], seen: set[str]
    ) -> None:
        if self.page is None:
            return
        anchors = self.page.locator("a[href*='job-listings']")
        count = await anchors.count()
        for index in range(count):
            anchor = anchors.nth(index)
            try:
                href = await anchor.get_attribute("href")
                title = (await anchor.inner_text()).strip()
            except Exception:
                continue
            if not href or not title or len(title) < 5:
                continue
            job = self._job_dict("", title, location, href, title)
            if job["external_id"] not in seen:
                seen.add(job["external_id"])
                jobs.append(job)

    @staticmethod
    def _job_dict(company: str, title: str, location: str, url: str, description: str) -> dict[str, Any]:
        absolute_url = urljoin(NaukriAdapter.BASE, url)
        return {
            "external_id": NaukriAdapter.external_id(company, title, absolute_url),
            "company": company.strip(),
            "title": title.strip(),
            "location": location.strip(),
            "url": absolute_url,
            "description": description.strip(),
        }

    @staticmethod
    async def _first_text(locator, selectors: list[str]) -> str:
        for selector in selectors:
            try:
                item = locator.locator(selector).first
                if await item.count():
                    value = (await item.inner_text()).strip()
                    if value:
                        return value
            except Exception:
                continue
        return ""

    @staticmethod
    async def _first_href(locator, selectors: list[str]) -> str:
        for selector in selectors:
            try:
                item = locator.locator(selector).first
                if await item.count():
                    value = await item.get_attribute("href")
                    if value:
                        return value
            except Exception:
                continue
        return ""

    async def apply_to_job(
        self,
        job: dict[str, Any],
        candidate: dict[str, Any],
        screenshot_dir: str | Path,
    ) -> ApplicationResult:
        if self.page is None:
            raise RuntimeError("Naukri adapter is not open")

        screenshot_root = Path(screenshot_dir)
        screenshot_root.mkdir(parents=True, exist_ok=True)
        screenshot_path = screenshot_root / f"{job['external_id']}.png"

        try:
            await self.page.goto(job["url"], wait_until="domcontentloaded", timeout=30000)
            await self.page.wait_for_timeout(1200)
        except Exception as exc:
            return await self._manual("navigation_failed", screenshot_path, str(exc))

        body_text = (await self.page.locator("body").inner_text()).lower()
        if self._contains_any(body_text, ["captcha", "enter otp", "one time password", "mfa"]):
            return await self._manual("captcha_or_authentication_required", screenshot_path)
        if self._contains_any(body_text, ["login to apply", "please login", "sign in to apply"]):
            return await self._manual("login_required", screenshot_path)
        if self._contains_any(body_text, ["already applied", "you have applied"]):
            await self._save_screenshot(screenshot_path)
            return ApplicationResult("SKIPPED", "already_applied", str(screenshot_path))

        apply_button = self.page.get_by_role("button", name=re.compile(r"^\s*apply(?: now)?\s*$", re.I)).first
        if await apply_button.count() == 0:
            apply_button = self.page.get_by_text(re.compile(r"^\s*apply(?: now)?\s*$", re.I)).first

        if await apply_button.count() == 0:
            return await self._manual("apply_button_not_found", screenshot_path)

        try:
            await apply_button.click()
            await self.page.wait_for_timeout(1500)
        except Exception as exc:
            return await self._manual("apply_click_failed", screenshot_path, str(exc))

        current_url = self.page.url.lower()
        body_text = (await self.page.locator("body").inner_text()).lower()
        if self._contains_any(body_text, ["captcha", "enter otp", "one time password", "mfa"]):
            return await self._manual("captcha_or_authentication_required", screenshot_path)
        if self._contains_any(body_text, ["application submitted", "applied successfully", "application sent"]):
            await self._save_screenshot(screenshot_path)
            return ApplicationResult("APPLIED", "application_confirmed", str(screenshot_path))

        if "naukri.com" not in current_url:
            return await self._manual("external_application_site", screenshot_path)

        if await self._has_form_fields_needing_input(candidate):
            return await self._manual("unsupported_or_incomplete_application_form", screenshot_path)

        submit = self.page.get_by_role("button", name=re.compile(r"submit|apply", re.I)).last
        if await submit.count() > 0:
            try:
                await submit.click()
                await self.page.wait_for_timeout(1200)
                body_text = (await self.page.locator("body").inner_text()).lower()
                if self._contains_any(body_text, ["application submitted", "applied successfully", "application sent"]):
                    await self._save_screenshot(screenshot_path)
                    return ApplicationResult("APPLIED", "application_confirmed", str(screenshot_path))
            except Exception as exc:
                return await self._manual("application_submit_failed", screenshot_path, str(exc))

        return await self._manual("application_confirmation_not_detected", screenshot_path)

    async def _has_form_fields_needing_input(self, candidate: dict[str, Any]) -> bool:
        if self.page is None:
            return True
        fields = self.page.locator("input:not([type='hidden']), textarea, select")
        count = await fields.count()
        for index in range(count):
            field = fields.nth(index)
            try:
                if not await field.is_visible():
                    continue
                required = await field.get_attribute("required")
                value = await field.input_value() if await field.get_attribute("type") != "file" else ""
                if value:
                    continue
                if required is not None:
                    return True
            except Exception:
                return True
        return False

    async def _manual(self, reason: str, screenshot_path: Path, detail: str = "") -> ApplicationResult:
        await self._save_screenshot(screenshot_path)
        full_reason = reason if not detail else f"{reason}: {detail}"
        return ApplicationResult("MANUAL_ACTION_REQUIRED", full_reason, str(screenshot_path))

    async def _save_screenshot(self, path: Path) -> None:
        if self.page is None:
            return
        try:
            await self.page.screenshot(path=str(path), full_page=True)
        except Exception:
            pass

    @staticmethod
    def _contains_any(text: str, phrases: list[str]) -> bool:
        return any(phrase in text for phrase in phrases)
