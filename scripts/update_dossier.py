import json
import os
import re
import urllib.request

USERNAME = os.environ.get("GITHUB_USERNAME", "Snigdha-Mondal")
TOKEN = os.environ["GITHUB_TOKEN"]
SVG_PATH = "assets/dossier.svg"
LINE_LEN = 74

QUERY = """
query($login: String!) {
  user(login: $login) {
    id
    followers { totalCount }
    repositoriesContributedTo(contributionTypes: [COMMIT, PULL_REQUEST, REPOSITORY]) {
      totalCount
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        stargazerCount
        defaultBranchRef {
          target {
            ... on Commit {
              history(first: 100) {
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
  }
}
"""

req = urllib.request.Request(
    "https://api.github.com/graphql",
    data=json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode(),
    headers={
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json",
        "User-Agent": "dossier-updater",
    },
)
with urllib.request.urlopen(req) as resp:
    data = json.loads(resp.read().decode())["data"]["user"]

repos = data["repositories"]["totalCount"]
contributed = data["repositoriesContributedTo"]["totalCount"]
followers = data["followers"]["totalCount"]
cc = data["contributionsCollection"]
commits = cc["totalCommitContributions"] + cc["restrictedContributionsCount"]

stars = 0
added = 0
deleted = 0
for repo in data["repositories"]["nodes"]:
    stars += repo["stargazerCount"]
    branch = repo.get("defaultBranchRef")
    if not branch or not branch.get("target"):
        continue
    for c in branch["target"].get("history", {}).get("nodes", []):
        author = (c.get("author") or {}).get("user")
        if author and author.get("login", "").lower() == USERNAME.lower():
            added += c.get("additions", 0)
            deleted += c.get("deletions", 0)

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

row_repos = format_row(610, "Repos:", f"{repos:,} {{Contributed: {contributed:,}}} | Stars: {stars:,}")
row_commits = format_row(630, "Commits:", f"{commits:,} | Followers: {followers:,}")
row_loc = format_row(650, "Lines of Code on GitHub:", f"{loc_total:,} ( {added:,}++, {deleted:,}-- )")

svg = re.sub(r'  <text x="420" y="610".*?</text>', row_repos, svg)
svg = re.sub(r'  <text x="420" y="630".*?</text>', row_commits, svg)
svg = re.sub(r'  <text x="420" y="650".*?</text>', row_loc, svg)

with open(SVG_PATH, "w", encoding="utf-8") as f:
    f.write(svg)