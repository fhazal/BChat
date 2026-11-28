"""0.9.4: Oper > Wallops... says when your own +w is off, with a 'Turn on' link that sends MODE <you> +w."""
import re

from bchat.config import make_theme
from bchat.oper import MessageDialog
from bchat.protocol import contrast
from test_093_oper import ME, VERSIONS, connected, done, make_oper
from test_live import wait


def hint_shown(d):
    return d.plus_w.isVisibleTo(d)


def test_hint_shows_while_plus_w_is_off_and_turn_on_sends_the_mode(app, tmp_path):
    srv, win, s = connected(app, tmp_path, VERSIONS["beeircd"])
    make_oper(app, srv, s)
    assert not s.wallops_on
    d = MessageDialog(win, s, "wallops")
    assert hint_shown(d) and "Turn on" in d.plus_w.text()
    d.plus_w.linkActivated.emit("on")
    assert wait(app, lambda: f"MODE {ME} +w" in srv.received)
    assert hint_shown(d) and "Turning on..." in d.plus_w.text()      # stays until the server says so
    assert not any(x.startswith("WALLOPS") for x in srv.received)    # Turn on sends nothing else
    srv.send(f":{ME} MODE {ME} :+w")
    assert wait(app, lambda: s.wallops_on and not hint_shown(d))
    srv.send(f":{ME} MODE {ME} :-w")                                 # off again: the hint comes back with its link
    assert wait(app, lambda: not s.wallops_on and hint_shown(d) and "Turn on" in d.plus_w.text())
    d.reject()
    done(srv, win)


def test_no_hint_when_plus_w_is_already_on(app, tmp_path):
    srv, win, s = connected(app, tmp_path, VERSIONS["solanum"])
    make_oper(app, srv, s)
    srv.send(f":srv 221 {ME} +iow")
    assert wait(app, lambda: s.wallops_on)
    d = MessageDialog(win, s, "wallops")
    assert not hint_shown(d)
    d.text.setText("hello")
    d.go.click()
    assert wait(app, lambda: "WALLOPS :hello" in srv.received)
    assert f"MODE {ME} +w" not in srv.received
    done(srv, win)


def test_global_notice_has_no_plus_w_hint(app, tmp_path):
    srv, win, s = connected(app, tmp_path, VERSIONS["solanum"])
    make_oper(app, srv, s)
    d = MessageDialog(win, s, "global")
    assert d.plus_w is None
    d.reject()
    done(srv, win)


def test_wallops_changed_fires_only_on_a_real_change(app, tmp_path):
    srv, win, s = connected(app, tmp_path)
    seen = []
    s.wallops_changed.connect(lambda: seen.append(s.wallops_on))
    srv.send(f":{ME} MODE {ME} :+iw")
    srv.send(f":srv 221 {ME} +iw")                                    # same as before: no second signal
    assert wait(app, lambda: s.wallops_on)
    srv.send(f":{ME} MODE {ME} :-w")
    assert wait(app, lambda: seen == [True, False])
    done(srv, win)


def test_dialog_shrinks_when_the_server_says_plus_w(app, tmp_path):
    """QA W-1: no empty gap is left where the hint was."""
    srv, win, s = connected(app, tmp_path, VERSIONS["beeircd"])
    make_oper(app, srv, s)
    d = MessageDialog(win, s, "wallops")
    d.show(); app.processEvents()
    tall = d.height()
    d.plus_w.linkActivated.emit("on")
    srv.send(f":{ME} MODE {ME} :+w")
    assert wait(app, lambda: s.wallops_on)
    app.processEvents()
    fresh = MessageDialog(win, s, "wallops")
    fresh.show(); app.processEvents()
    assert d.height() == fresh.height() < tall
    d.reject(); fresh.reject()
    done(srv, win)


def test_turning_on_gets_its_link_back_after_the_link_drops(app, tmp_path):
    """QA W-2 and W-3: offline there is no link and Turn on sends nothing; back online the link returns."""
    srv, win, s = connected(app, tmp_path, VERSIONS["beeircd"])
    make_oper(app, srv, s)
    d = MessageDialog(win, s, "wallops")
    d.plus_w.linkActivated.emit("on")
    assert "Turning on..." in d.plus_w.text()
    assert wait(app, lambda: f"MODE {ME} +w" in srv.received)
    s._set_state("disconnected")
    assert d.plus_w.isVisibleTo(d) and "Turn" not in d.plus_w.text()
    before = len(srv.received)
    d.turn_on()                                                      # a stale click while offline
    app.processEvents()
    assert len(srv.received) == before and "Turn" not in d.plus_w.text()
    s._set_state("connected")
    assert "Turn on" in d.plus_w.text() and "Turning on..." not in d.plus_w.text()
    d.reject()
    done(srv, win)


def test_away_or_lag_does_not_reset_turning_on(app, tmp_path):
    srv, win, s = connected(app, tmp_path, VERSIONS["beeircd"])
    make_oper(app, srv, s)
    d = MessageDialog(win, s, "wallops")
    d.plus_w.linkActivated.emit("on")
    s.state_changed.emit()                                           # same link, something else changed
    assert "Turning on..." in d.plus_w.text()
    d.reject()
    done(srv, win)


def test_hint_text_reads_on_light_themes(app, tmp_path):
    """QA W-4: the muted hint text is guarded to 4.5:1 like the link."""
    srv, win, s = connected(app, tmp_path, VERSIONS["beeircd"])
    make_oper(app, srv, s)
    for name in ("Catppuccin Latte", "Solarized Light", "Catppuccin Mocha"):
        win.cfg.theme = t = make_theme(name)
        d = MessageDialog(win, s, "wallops")
        fg = re.search(r"color: (#[0-9a-fA-F]{6})", d.plus_w.styleSheet()).group(1)
        link = re.search(r'color:(#[0-9a-fA-F]{6})', d.plus_w.text()).group(1)
        assert contrast(fg, t.window) >= 4.5 and contrast(link, t.window) >= 4.5, name
        d.reject()
    done(srv, win)
