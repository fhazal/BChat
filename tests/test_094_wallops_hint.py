"""0.9.4: Oper > Wallops... says when your own +w is off, with a 'Turn on' link that sends MODE <you> +w."""
from bchat.oper import MessageDialog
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
