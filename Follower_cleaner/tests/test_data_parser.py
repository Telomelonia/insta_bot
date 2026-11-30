"""Parser tests covering each Instagram HTML export layout seen so far.

Fixtures are trimmed copies of real export markup (usernames changed).
"""

import pytest

from instagram_manager.models.data_parser import InstagramDataParser

PAGE = "<html><body><main>{}</main></body></html>"

# Followers (all versions) and following (pre-2026): link text is the username.
LINK_BLOCK = """
<div class="pam _3-95 _2ph- _a6-g uiBoxWhite noborder">
 <div class="_a6-p"><div>
  <div><a href="https://www.instagram.com/{u}" target="_blank">{u}</a></div>
  <div>Nov 20, 2026 7:51 am</div>
 </div></div>
</div>"""

# Following (2026+): username moved to an <h2>, link text is the full URL.
H2_BLOCK = """
<div class="pam _3-95 _2ph- _a6-g uiBoxWhite noborder">
 <h2 class="_3-95 _2pim _a6-h _a6-i">{u}</h2>
 <div class="_a6-p"><div>
  <div><a href="https://www.instagram.com/_u/{u}" target="_blank">https://www.instagram.com/_u/{u}</a></div>
  <div>Nov 29, 2026 5:15 am</div>
 </div></div>
</div>"""

# Follow requests (2026+): a Name/Username table, no link, nested duplicate block.
TABLE_BLOCK = """
<div class="pam _3-95 _2ph- _a6-g uiBoxWhite noborder">
 <div class="_3-95 _a6-p">
  <div class="pam _3-95 _2ph- _a6-g uiBoxWhite noborder"><div class="_a6-p">
   <table style="table-layout: fixed;">
    <tr><td class="_a6_q">Name</td><td class="_2piu _a6_r">Some Person</td></tr>
    <tr><td class="_a6_q">Username</td><td class="_2piu _a6_r">{u}</td></tr>
   </table>
  </div></div>
 </div>
 <div class="_3-94 _a6-o">Oct 24, 2026 6:51 am</div>
</div>"""


def parse(tmp_path, html):
    f = tmp_path / "page.html"
    f.write_text(PAGE.format(html), encoding="utf-8")
    return InstagramDataParser().parse_html_file(str(f))


def test_link_text_layout(tmp_path):
    users = parse(tmp_path, LINK_BLOCK.format(u="alice") + LINK_BLOCK.format(u="bob"))
    assert [u["username"] for u in users] == ["alice", "bob"]
    assert users[0]["timestamp"] == "Nov 20, 2026 7:51 am"
    assert users[0]["url"] == "https://www.instagram.com/alice/"


def test_h2_layout_uses_username_not_url(tmp_path):
    users = parse(tmp_path, H2_BLOCK.format(u="carol.x"))
    assert [u["username"] for u in users] == ["carol.x"]
    assert users[0]["url"] == "https://www.instagram.com/carol.x/"
    assert users[0]["timestamp"] == "Nov 29, 2026 5:15 am"


def test_table_layout_is_parsed_once(tmp_path):
    users = parse(tmp_path, TABLE_BLOCK.format(u="dave_1") + TABLE_BLOCK.format(u="erin"))
    assert [u["username"] for u in users] == ["dave_1", "erin"]
    assert users[0]["timestamp"] == "Oct 24, 2026 6:51 am"


def test_non_followers_across_mixed_layouts(tmp_path):
    p = InstagramDataParser()
    followers = tmp_path / "followers_1.html"
    following = tmp_path / "following.html"
    followers.write_text(PAGE.format(LINK_BLOCK.format(u="alice")), encoding="utf-8")
    following.write_text(
        PAGE.format(H2_BLOCK.format(u="Alice") + H2_BLOCK.format(u="bob")), encoding="utf-8"
    )
    p.parse_followers(str(followers))
    p.parse_following(str(following))
    assert [u["username"] for u in p.find_non_followers()] == ["bob"]


def test_followers_split_across_files(tmp_path):
    p = InstagramDataParser()
    paths = []
    for i, name in enumerate(["alice", "bob"], start=1):
        f = tmp_path / f"followers_{i}.html"
        f.write_text(PAGE.format(LINK_BLOCK.format(u=name)), encoding="utf-8")
        paths.append(str(f))
    p.parse_followers(paths)
    assert [u["username"] for u in p.followers] == ["alice", "bob"]


# --- date range coverage -------------------------------------------------

from datetime import date

from instagram_manager.models.data_parser import (
    export_date_from_filename,
    parse_timestamp,
)


def _block(u, ts):
    return LINK_BLOCK.format(u=u).replace("Nov 20, 2026 7:51 am", ts)


def _parser_with(tmp_path, followers, following):
    p = InstagramDataParser()
    fo = tmp_path / "followers_1.html"
    fi = tmp_path / "following.html"
    fo.write_text(PAGE.format("".join(_block(u, t) for u, t in followers)), encoding="utf-8")
    fi.write_text(PAGE.format("".join(_block(u, t) for u, t in following)), encoding="utf-8")
    p.parse_followers(str(fo))
    p.parse_following(str(fi))
    return p


def test_parse_timestamp():
    assert parse_timestamp("Nov 30, 2025 6:03 am").date() == date(2025, 11, 30)
    assert parse_timestamp("Mar 02, 2024 8:03 pm").hour == 20
    assert parse_timestamp("garbage") is None


def test_export_date_from_filename():
    assert export_date_from_filename("C:/x/instagram-me-2025-11-29-ExqQB8WC.zip") == date(2025, 11, 29)
    assert export_date_from_filename("export.zip") is None


def test_merge_earlier_followers_removes_false_non_followers(tmp_path):
    new = _parser_with(
        tmp_path,
        followers=[("recent", "Jan 05, 2026 1:00 pm")],
        following=[("recent", "Jan 01, 2026 1:00 pm"), ("old_friend", "Mar 24, 2022 5:51 am"),
                   ("ghost", "Feb 01, 2023 1:00 pm")],
    )
    earlier_dir = tmp_path / "earlier"
    earlier_dir.mkdir()
    earlier = _parser_with(earlier_dir, followers=[("old_friend", "Mar 24, 2022 5:51 am")], following=[])
    new.merge_followers(earlier.followers)
    assert [u["username"] for u in new.find_non_followers()] == ["ghost"]


def test_looks_partial_when_followers_start_much_later(tmp_path):
    p = _parser_with(
        tmp_path,
        followers=[("a", "Nov 30, 2025 6:03 am")],
        following=[("b", "Mar 24, 2022 5:51 am")],
    )
    assert p.looks_partial() is True


def test_full_export_does_not_look_partial(tmp_path):
    p = _parser_with(
        tmp_path,
        followers=[("a", "Apr 01, 2022 6:03 am")],
        following=[("b", "Mar 24, 2022 5:51 am")],
    )
    assert p.looks_partial() is False
