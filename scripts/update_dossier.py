import json
import os
import re
import time
import urllib.error
import urllib.request

USERNAME = os.environ.get("GITHUB_USERNAME", "Snigdha-Mondal")
TOKEN = os.environ["GITHUB_TOKEN"]
SVG_PATH = "assets/dossier.svg"
LINE_LEN = 74


def graphql(query, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "dossier-updater",
        },
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode())["data"]
        except urllib.error.HTTPError as e:
            if e.code in (502, 503, 504) and attempt < 2:
                time.sleep(2 * (attempt + 1))
                continue
            raise


SUMMARY_QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositoriesContributedTo(contributionTypes: [COMMIT, PULL_REQUEST, REPOSITORY]) {
      totalCount
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, orderBy: {field: PUSHED_AT, direction: DESC}) {
      totalCount
      nodes {
        name
        stargazerCount
      }
    }
  }
}
"""

REPO_LOC_QUERY = """
query($login: String!, $name: String!) {
  repository(owner: $login, name: $name) {
    defaultBranchRef {
      target {
        ... on Commit {
          history(first: 50) {
            nodes {
              additions
              deletions
              author {
                user { login }
              }
            }
          }
        }
      }
    }
  }
}
"""

user = graphql(SUMMARY_QUERY, {"login": USERNAME})["user"]

repos = user["repositories"]["totalCount"]
contributed = user["repositoriesContributedTo"]["totalCount"]
followers = user["followers"]["totalCount"]
cc = user["contributionsCollection"]
commits = cc["totalCommitContributions"] + cc["restrictedContributionsCount"]

repo_nodes = user["repositories"]["nodes"]
stars = sum(r["stargazerCount"] for r in repo_nodes)

added = 0
deleted = 0
for r in repo_nodes[:30]:
    try:
        repo_data = graphql(REPO_LOC_QUERY, {"login": USERNAME, "name": r["name"]})["repository"]
        branch = (repo_data or {}).get("defaultBranchRef")
        if not branch or not branch.get("target"):
            continue
        for c in branch["target"].get("history", {}).get("nodes", []):
            author = (c.get("author") or {}).get("user")
            if author and author.get("login", "").lower() == USERNAME.lower():
                added += c.get("additions", 0)
                deleted += c.get("deletions", 0)
    except Exception:
        continue

loc_total = added + deleted


def format_row(y, key, val):
    prefix = f". {key} "
    suffix = f" {val}"
    dots = "." * max(2, LINE_LEN - len(prefix) - len(suffix))
    return (
        f'  <text x="420" y="{y}" class="mono" xml:space="preserve">'
        f'<tspan class="dot">. </tspan>'
        f'<tspan class="key">{key} </tspan>'
        f'<tspan class="dots">{dots}</tspan>'
        f'<tspan class="val">{suffix}</tspan>'
        f"</text>"
    )


with open(SVG_PATH, "r", encoding="utf-8") as f:
    svg = f.read()

row_repos = format_row(630, "Repos:", f"{repos:,} {{Contributed: {contributed:,}}} | Stars: {stars:,}")
row_commits = format_row(650, "Commits:", f"{commits:,} | Followers: {followers:,}")
row_loc = format_row(670, "Lines of Code on GitHub:", f"{loc_total:,} ( {added:,}++, {deleted:,}-- )")

svg = re.sub(r'  <text x="420" y="630".*?</text>', row_repos, svg)
svg = re.sub(r'  <text x="420" y="650".*?</text>', row_commits, svg)
svg = re.sub(r'  <text x="420" y="670".*?</text>', row_loc, svg)

with open(SVG_PATH, "w", encoding="utf-8") as f:
    f.write(svg) 