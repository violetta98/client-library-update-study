import base64
import gzip
import json

from compare import failure_change, request_changes
from confirm import separated
from transitions import level, pairs, release


def ok_run(version="1.0", path="/a?x=1", headers=(), body="{}"):
    return {"version": version, "requests": [
        {"method": "GET", "path": path, "headers": [list(h) for h in headers], "body": body}]}


def fail(fault="503", attempts=1, block=1.0, censored=False, gaps=(), error="E"):
    return {"fault": fault, "attempts": attempts, "block_s": block, "censored": censored,
            "gaps": list(gaps), "error": error}


def test_same_requests():
    old = [ok_run(headers=[("user-agent", "lib/1.0")])] * 2
    new = [ok_run("2.0", headers=[("user-agent", "lib/2.0")])] * 2
    assert request_changes(old, new) == []


def test_a_varying_value_in_a_form_does_not_hide_a_new_field():
    def run(version, body):
        return ok_run(version, headers=[("content-type", "application/x-www-form-urlencoded")], body=body)
    old = [run("1.0", f"nonce={n}&text=a") for n in ("xk", "pq")]
    new = [run("2.0", f"nonce={n}&text=a&key=b") for n in ("zz", "rs")]
    assert [name for name, _, _ in request_changes(old, new)] == ["0: body meaning key"]


def test_json_bytes_change_but_meaning_does_not():
    names = [c[0] for c in request_changes([ok_run(body='{"a": 1}')], [ok_run(body='{"a":1}')])]
    assert names == ["0: body bytes"]


def test_noise_is_ignored():
    old = [ok_run(path="/a?n=5"), ok_run(path="/a?n=6")]
    assert request_changes(old, [ok_run(path="/a?n=7")]) == []


def test_new_header():
    changed = request_changes([ok_run()], [ok_run(headers=[("x-amz-checksum-crc32", "abc")])])
    assert [c[0] for c in changed] == ["0: header x-amz-checksum-crc32"]


def names(old, new):
    return [c[0].split(": ", 1)[-1] for c in request_changes(old, new)]


def test_random_value_does_not_hide_other_values():
    old = [ok_run(body='{"id": 1, "mode": "a"}'), ok_run(body='{"id": 2, "mode": "a"}')]
    new = [ok_run(body='{"id": 3, "mode": "b"}'), ok_run(body='{"id": 4, "mode": "b"}')]
    assert names(old, new) == ["body meaning $.mode"]
    assert names([ok_run(path="/a?n=1&m=1"), ok_run(path="/a?n=2&m=1")],
                 [ok_run(path="/a?n=3&m=2"), ok_run(path="/a?n=4&m=2")]) == ["query meaning m"]


def test_new_header_with_random_value():
    new = [ok_run(headers=[("idempotency-key", "k1")]), ok_run(headers=[("idempotency-key", "k2")])]
    assert names([ok_run()] * 2, new) == ["header idempotency-key"]
    assert names(new, [ok_run()] * 2) == ["header idempotency-key"]


def test_number_that_looks_like_the_version():
    assert names([ok_run("9.0", body='{"t": 9.0}')], [ok_run("9.1", body='{"t": 9.0}')]) == []
    assert names([ok_run("9.0", headers=[("x-lib", "9.0")])], [ok_run("9.1", headers=[("x-lib", "9.1")])]) == []
    assert "path" in names([ok_run("1.0", path="/v1")], [ok_run("2.0", path="/v2")])


def test_gzip_body():
    def packed(text, time):
        return ok_run(body=gzip.compress(text.encode(), mtime=time).decode("latin1"))
    assert names([packed('{"a": 1}', 1)] * 2, [packed('{"a": 1}', 2)] * 2) == []
    assert "body meaning $.a" in names([packed('{"a": 1}', 1)] * 2, [packed('{"a": 2}', 2)] * 2)


def test_pairs_and_levels():
    dates = {("x", "1.0.5"): "2020-01", ("x", "1.1.0"): "2020-05", ("x", "2.0.0"): "2020-03", ("x", "2.1.0"): "2020-06"}
    assert list(pairs([v for _, v in dates], dates, "x")) == [("1.0.5", "1.1.0"), ("1.0.5", "2.0.0"), ("2.0.0", "2.1.0")]
    assert (level("1.0.5", "2.0.0"), level("1.0", "1.1.0"), level("1.0.0", "1.0.1")) == ("major", "minor", "patch")


def test_failure_rule():
    assert failure_change(fail(attempts=1), fail(attempts=3)) == "attempts"
    assert failure_change(fail(block=1), fail(block=9)) == ""
    assert failure_change(fail("stall", block=30), fail("stall", block=31)) == ""
    assert failure_change(fail("stall", block=30), fail("stall", block=60)) == "waiting limit"
    assert failure_change(fail("stall", block=10), fail("stall", block=None, censored=True)) != ""
    assert failure_change(fail("once_reset", error="E"), fail("once_reset", 2, error="")) == "outcome"


def test_random_number_of_attempts_until_a_deadline():
    assert failure_change(fail(attempts=208), fail(attempts=174)) == ""
    assert failure_change(fail(attempts=5), fail(attempts=3)) == "attempts"
    assert failure_change(fail(attempts=200), fail(attempts=3)) == "attempts"


def test_both_runs_cut_off():
    def cut(attempts, fault="503"):
        return fail(fault, attempts, None, True, [1.0])
    assert failure_change(cut(5), cut(330)) == "attempts"
    assert failure_change(cut(5), cut(6)) == ""
    assert failure_change(cut(100), cut(110)) == ""
    assert failure_change(cut(2, "stall"), cut(6, "stall")) == "attempts"


def test_version_numbers_of_all_languages():
    assert release("v1.10.0") > release("v1.9.3") and release("2.0.1.RELEASE")[:3] == (2, 0, 1)
    assert release("v3.2.1+incompatible") == (3, 2, 1, 0)
    assert level("v1.9.3", "v1.10.0") == "minor" and level("5.4.0.Final", "6.0.0.Final") == "major"


def test_confirmed_only_without_overlap():
    def runs(*attempts):
        return [fail(attempts=a) for a in attempts]
    assert separated(runs(1, 1, 1, 1, 1), runs(3, 3, 3, 3, 3)) == "attempts"
    assert separated(runs(3, 4, 3, 3, 4), runs(4, 5, 4, 5, 5)) == ""


def test_client_telemetry_is_not_a_change():
    assert names([ok_run(headers=[("x-amz-user-agent", "aws-sdk-js/3.1")])], [ok_run(headers=[("x-amz-user-agent", "aws-sdk-js/3.2")])]) == []
    old, new = ({"a": [{"key": "telemetry.sdk.version", "value": v}, {"key": "b", "value": 1}]} for v in ("1", "2"))
    assert names([ok_run(body=json.dumps(old))], [ok_run(body=json.dumps(new))]) == ["body bytes"]
    data = [base64.b64encode(json.dumps({"event": e, "properties": {"$lib_version": v}}).encode()).decode()
            for e, v in (("a", "1.0"), ("a", "2.0"), ("b", "2.0"))]
    assert names([ok_run(path="/t?data=" + data[0])], [ok_run(path="/t?data=" + data[1])]) == ["query bytes"]
    assert "query meaning data $.event" in names([ok_run(path="/t?data=" + data[1])], [ok_run(path="/t?data=" + data[2])])


def test_client_names_its_version_with_prefix_or_suffix():
    def named(version, text):
        return dict(ok_run(headers=[("x-client", text)]), version=version)
    assert names([named("v1.11.2", "go/1.11.2")], [named("v1.12.1", "go/1.12.1")]) == []
    assert names([named("7.1.3.RELEASE", "lettuce 7.1.3")], [named("7.2.3.RELEASE", "lettuce 7.2.3")]) == []
