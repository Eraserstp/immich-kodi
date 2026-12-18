import json
from datetime import datetime

import xbmc
import xbmcaddon
import xbmcgui
import xbmcplugin

import iso8601
from utils import (
    API_KEY,
    HANDLE,
    conn,
    datelong,
    get_playback,
    strftime_polyfill,
    timestamp,
)

addon = xbmcaddon.Addon()


def slideshow():
    a = xbmcgui.Dialog().input(
        heading=addon.getLocalizedString(30012), type=xbmcgui.INPUT_DATE
    )
    b = xbmcgui.Dialog().input(
        heading=addon.getLocalizedString(30013), type=xbmcgui.INPUT_DATE
    )
    if not a or not b:
        xbmcplugin.endOfDirectory(HANDLE)
        return

    a = datetime.strptime(a.replace(" ", "0"), "%d/%m/%Y")
    b = datetime.strptime(b.replace(" ", "0"), "%d/%m/%Y")
    if a > b:
        a, b = b, a

    headers = {
        "Accept": "application/json",
        "User-agent": xbmc.getUserAgent(),
        "x-api-key": API_KEY,
        "Content-Type": "application/json",
    }
    search_filter = {
        "takenAt": {
            "gte": a.strftime("%Y-%m-%dT00:00:00.000Z"),
            "lt": b.strftime("%Y-%m-%dT23:59:59.999Z"),
        },
        "trashedAt": {"eq": None},
    }

    playlist = xbmc.PlayList(1)
    cursor = None
    while True:
        body = {"filter": search_filter, "size": 1000, "withExif": True}
        if cursor:
            body["cursor"] = cursor
        conn.request(
            "POST",
            "/api/search/metadata",
            body=json.dumps(body),
            headers=headers,
        )
        response = conn.getresponse()
        if response.status != 200:
            break
        payload = json.loads(response.read().decode("utf-8"))
        block = payload.get("assets") or {}
        items = block.get("items") or []
        for i in items:
            playlist.add(
                get_playback(
                    i["id"],
                    i.get("type"),
                    (i.get("exifInfo") or {}).get("projectionType"),
                ),
                xbmcgui.ListItem(
                    strftime_polyfill(
                        iso8601.parse_date(i["localDateTime"][:-5]),
                        datelong + " " + timestamp,
                    )
                ),
                False,
            )
        cursor = block.get("nextCursor")
        if not items or not cursor:
            break
