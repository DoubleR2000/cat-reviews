// node --test tools/comment-relay/worker.test.mjs   (no network: GitHub is a fake)
import { test } from "node:test";
import assert from "node:assert/strict";
import { handle } from "./worker.js";

const SITE_PAGE = "https://doubler2000.github.io/cat-reviews/reviews/I-018/";

function post(fields, headers = { referer: SITE_PAGE }) {
  const body = new URLSearchParams(fields);
  return new Request("https://relay.example/", { method: "POST", body, headers });
}

function fakeGitHub(status = 201) {
  const calls = [];
  const doFetch = async (url, init) => { calls.push({ url, init }); return new Response("{}", { status }); };
  return { calls, doFetch };
}

const env = { GITHUB_TOKEN: "test-token" };
const good = { review: "I-018", title: "A century of industry trends", name: "Ann", email: "ann@example.com",
  message: "Your drawdown is off on my data.", botcheck: "" };

test("a comment from the site becomes one issue in the private repo, then thanks", async () => {
  const gh = fakeGitHub();
  const res = await handle(post(good), env, gh.doFetch);
  assert.equal(res.status, 303);
  assert.equal(res.headers.get("location"), "https://doubler2000.github.io/cat-reviews/thanks/");
  assert.equal(gh.calls.length, 1);
  assert.equal(gh.calls[0].url, "https://api.github.com/repos/DoubleR2000/cat-comments/issues");
  assert.equal(gh.calls[0].init.headers.authorization, "Bearer test-token");
  const issue = JSON.parse(gh.calls[0].init.body);
  assert.deepEqual(issue.labels, ["comment", "new"]);
  assert.match(issue.title, /^I-018: Your drawdown is off/);
  assert.match(issue.body, /Ann <ann@example\.com>/);
  assert.match(issue.body, /Your drawdown is off on my data\./);
});

test("a filled trap field is a bot: thanks, but nothing filed", async () => {
  const gh = fakeGitHub();
  const res = await handle(post({ ...good, botcheck: "on" }), env, gh.doFetch);
  assert.equal(res.status, 303);
  assert.equal(gh.calls.length, 0);
});

test("a post from another site is refused and nothing filed", async () => {
  const gh = fakeGitHub();
  const res = await handle(post(good, { referer: "https://evil.example/x", origin: "https://evil.example" }), env, gh.doFetch);
  assert.equal(res.status, 403);
  assert.equal(gh.calls.length, 0);
});

test("an empty comment is refused", async () => {
  const gh = fakeGitHub();
  const res = await handle(post({ ...good, message: "   " }), env, gh.doFetch);
  assert.equal(res.status, 400);
  assert.equal(gh.calls.length, 0);
});

test("if GitHub refuses, the reader is told it was not saved", async () => {
  const res = await handle(post(good), env, fakeGitHub(401).doFetch);
  assert.equal(res.status, 502);
});

test("GET is refused", async () => {
  const res = await handle(new Request("https://relay.example/"), env, fakeGitHub().doFetch);
  assert.equal(res.status, 405);
});

test("over-long fields are cut", async () => {
  const gh = fakeGitHub();
  await handle(post({ ...good, message: "x".repeat(9000) }), env, gh.doFetch);
  const issue = JSON.parse(gh.calls[0].init.body);
  assert.ok(issue.body.length < 5400);
});
