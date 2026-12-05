// Comment relay for the CAT reviews site (a Cloudflare Worker).
//
// The review pages' "Comment privately" form posts here. Each comment becomes one issue in the
// private repo DoubleR2000/cat-comments, labelled "comment" and "new". Nothing is published.
// The GitHub key is a Worker secret (GITHUB_TOKEN), never on the page: a fine-grained token that
// can only write issues in that one repo. The reader is sent back to the site's thank-you page.

const SITE = "https://doubler2000.github.io";
const SITE_PATH = "/cat-reviews/";
const REPO = "DoubleR2000/cat-comments";
const LIMITS = { name: 100, email: 200, message: 5000, review: 20, title: 200 };

export default {
  async fetch(request, env) {
    return handle(request, env, fetch);
  },
};

export async function handle(request, env, doFetch) {
  if (request.method !== "POST") return new Response("POST only", { status: 405 });
  if (!fromSite(request)) return new Response("Forbidden", { status: 403 });

  const form = await request.formData();
  const field = (k) => String(form.get(k) ?? "").trim().slice(0, LIMITS[k] ?? 200);
  const thanks = Response.redirect(SITE + SITE_PATH + "thanks/", 303);

  if (String(form.get("botcheck") ?? "") !== "") return thanks; // the hidden trap field: a bot filled it
  const message = field("message");
  if (!message) return new Response("A comment is needed.", { status: 400 });

  const comment = {
    review: field("review"), title: field("title"), name: field("name"), email: field("email"), message,
  };
  const res = await doFetch(`https://api.github.com/repos/${REPO}/issues`, {
    method: "POST",
    headers: {
      authorization: `Bearer ${env.GITHUB_TOKEN}`,
      accept: "application/vnd.github+json",
      "user-agent": "cat-reviews-comment-relay",
      "content-type": "application/json",
    },
    body: JSON.stringify(issueFor(comment, new Date())),
  });
  if (!res.ok) return new Response("Sorry, your comment could not be saved. Please try again later.", { status: 502 });
  return thanks;
}

export function fromSite(request) {
  const origin = request.headers.get("origin") ?? "";
  const referer = request.headers.get("referer") ?? "";
  return origin === SITE || referer.startsWith(SITE + SITE_PATH);
}

export function issueFor(c, when) {
  const first = c.message.replace(/\s+/g, " ").slice(0, 60);
  return {
    title: `${c.review || "?"}: ${first}${c.message.length > 60 ? "…" : ""}`,
    labels: ["comment", "new"],
    body: [
      `**Review:** ${c.review || "?"} ${c.title}`,
      `**From:** ${c.name || "(no name)"}${c.email ? ` <${c.email}>` : " (no email)"}`,
      `**Received:** ${when.toISOString().slice(0, 16).replace("T", " ")} UTC`,
      "",
      "---",
      "",
      c.message,
    ].join("\n"),
  };
}
