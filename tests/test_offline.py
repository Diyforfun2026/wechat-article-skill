"""Offline unit tests for the WeChat article fetcher.

Standard library only — no network, no third-party packages.

Run:
    python3 -m unittest discover -s tests -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))

from url_normalize import (  # noqa: E402
    is_valid_wechat_article_url,
    normalize_wechat_url,
    strip_boundary_chars,
)
from strategies.captcha_check import captcha_reason, is_captcha_blocked  # noqa: E402
from strategies.meta_extract import extract_meta  # noqa: E402


class TestUrlNormalize(unittest.TestCase):
    def test_strip_boundary_chars(self):
        self.assertEqual(strip_boundary_chars('"https://mp.weixin.qq.com/s/abc"'), "https://mp.weixin.qq.com/s/abc")
        self.assertEqual(strip_boundary_chars("<https://mp.weixin.qq.com/s/abc>"), "https://mp.weixin.qq.com/s/abc")
        self.assertEqual(strip_boundary_chars("https://mp.weixin.qq.com/s/abc"), "https://mp.weixin.qq.com/s/abc")

    def test_strip_boundary_chars_is_layered(self):
        self.assertEqual(
            strip_boundary_chars('""https://mp.weixin.qq.com/s/abc""'),
            "https://mp.weixin.qq.com/s/abc",
        )

    def test_normalize_forces_https(self):
        self.assertEqual(
            normalize_wechat_url("http://mp.weixin.qq.com/s/abc"),
            "https://mp.weixin.qq.com/s/abc",
        )

    def test_normalize_unescapes_backslashes(self):
        self.assertEqual(
            normalize_wechat_url(r"https:\/\/mp.weixin.qq.com\/s\/abc"),
            "https://mp.weixin.qq.com/s/abc",
        )

    def test_normalize_bare_hostname(self):
        self.assertEqual(
            normalize_wechat_url("mp.weixin.qq.com/s/abc"),
            "https://mp.weixin.qq.com/s/abc",
        )

    def test_normalize_empty_input(self):
        self.assertEqual(normalize_wechat_url(""), "")
        self.assertEqual(normalize_wechat_url(None), "")

    def test_is_valid_article_url(self):
        self.assertTrue(is_valid_wechat_article_url("https://mp.weixin.qq.com/s/abc"))
        self.assertTrue(is_valid_wechat_article_url("https://mp.weixin.qq.com/s?__biz=xyz&mid=1"))

    def test_rejects_non_wechat_urls(self):
        self.assertFalse(is_valid_wechat_article_url("https://example.com/post/1"))
        self.assertFalse(is_valid_wechat_article_url("https://mp.weixin.qq.com/"))
        self.assertFalse(is_valid_wechat_article_url(""))


class TestCaptchaCheck(unittest.TestCase):
    def test_detects_tcaptcha_container(self):
        html = '<script src="https://captcha.gtimg.com/TCaptcha.js"></script>'
        self.assertTrue(is_captcha_blocked(html))

    def test_detects_cap_appid(self):
        html = '<script>window.cgiData = {"cap_appid": "123456789"};</script>'
        self.assertTrue(is_captcha_blocked(html))

    def test_detects_environment_abnormal(self):
        html = "<div>环境异常，请输入验证码后继续</div>"
        self.assertTrue(is_captcha_blocked(html))

    def test_normal_article_is_not_captcha(self):
        html = '<meta property="og:title" content="Normal article"><div id="js_content">body</div>'
        self.assertFalse(is_captcha_blocked(html))

    def test_empty_html_is_not_captcha(self):
        self.assertFalse(is_captcha_blocked(""))
        self.assertFalse(is_captcha_blocked(None))

    def test_captcha_reason_is_human_readable(self):
        html = '<script src="https://captcha.gtimg.com/TCaptcha.js"></script>'
        self.assertTrue(captcha_reason(html))
        self.assertNotIn("Unknown captcha", captcha_reason(html))

    def test_captcha_reason_for_empty(self):
        self.assertEqual(captcha_reason(""), "Empty response")


class TestMetaExtract(unittest.TestCase):
    SAMPLE = """<html><head>
    <meta property="og:title" content="Test Article">
    <meta property="og:description" content="A test description">
    <meta property="og:image" content="https://example.com/cover.jpg">
    <meta property="og:article:author" content="Test Author">
    <meta property="og:article:published_time" content="2026-06-10T12:00:00+08:00">
    </head><body></body></html>"""

    def test_extracts_all_meta_fields(self):
        meta = extract_meta(self.SAMPLE)
        self.assertEqual(meta.title, "Test Article")
        self.assertEqual(meta.description, "A test description")
        self.assertEqual(meta.cover, "https://example.com/cover.jpg")
        self.assertEqual(meta.author, "Test Author")
        self.assertEqual(meta.publish_time, "2026-06-10T12:00:00+08:00")

    def test_extracts_account_name(self):
        html = self.SAMPLE.replace(
            "<body>",
            '<body><strong class="profile_meta_nickname">Some Account</strong>',
        )
        meta = extract_meta(html)
        self.assertEqual(meta.account, "Some Account")

    def test_never_raises_on_garbage(self):
        meta = extract_meta("<<<not html at all>>>")
        self.assertEqual(meta.title, "")

    def test_empty_html(self):
        meta = extract_meta("")
        self.assertEqual(meta.title, "")


if __name__ == "__main__":
    unittest.main()
