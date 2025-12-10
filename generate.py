import os
import sys
import json
import random
import yaml
import trafilatura
from pathlib import Path
from jinja2 import Template
from openai import OpenAI
from concurrent.futures import ThreadPoolExecutor

WEBSITE_PROMPT = Template("""
We are working on a fun project to create a humorous imagining of what the Hacker News front page might look like in 10 years. Right now, we're working on a submission titled "{{title}}" (url: {{url}}). Create the web page for this submission (that is, the page that the URL points to). You must return the full HTML of the page, and ONLY that.
""")

COMMENTS_PROMPT = Template("""
We are working on a fun project to create a humorous imagining of what the Hacker News front page might look like in 10 years. Right now, we're working on a submission titled "{{title}}" (posted {{time_ago}}). The article text is below. You must create, in YAML, precisely {{num_comments}} simulated comments about the article. Return ONLY the YAML. Do NOT use ``` fences.

### EXAMPLE ###

comments:
  - user: "alice"
    time_ago: "2 hours ago"
    text: "Great job!"
    votes: 5
    comments:
      - user: "bob"
        time_ago: "5 minutes ago"
        text: "I agree."
        votes: 2
  - user: "charlie"
    time_ago: "1 hour ago"
    text: "Not bad, but could be better."
    votes: -1

### ARTICLE ###

{{article}}

""")

def html_to_text(html):
    return trafilatura.extract(html)

def llm(prompt):
    print(f"LLM:input:{prompt}", file=sys.stderr)
    response = client.chat.completions.create(
        model="gemini-3-pro-preview",
        messages=[{"role": "user", "content": prompt}],
    )
    print(f"LLM:output:{response}", file=sys.stderr)
    return response.choices[0].message.content

def make_website(submission):
    filename = f"pages/{submission['id']}.html"
    prompt = WEBSITE_PROMPT.render(**submission)
    result = llm(prompt)
    with open(filename, 'w') as f:
        f.write(result)

def make_comments(submission):
    filename = f"items/{submission['id']}.yaml"
    with open(f"pages/{submission['id']}.html") as f:
        article = html_to_text(f.read())
    prompt = COMMENTS_PROMPT.render(title=submission['title'], time_ago=submission['time_ago'], article=article, num_comments=random.randint(20, 100))
    result = llm(prompt)
    comments = yaml.safe_load(result)
    out = submission
    out['comments'] = comments['comments']
    with open(filename, 'w') as f:
        yaml.dump(out, f)

def make_submission(submission):
    if not Path(f"pages/{submission['id']}.html").exists():
        make_website(submission)
    if not Path(f"items/{submission['id']}.yaml").exists():
        make_comments(submission)

client = OpenAI(
    base_url="https://generativelanguage.googleapis.com/v1beta/openai",
    api_key=os.getenv("GEMINI_API_KEY"),
)

with open("submissions.json") as f:
    submissions = json.load(f)

if len(sys.argv) > 1:
    submission = next(filter(lambda s: s['id'] == sys.argv[2], submissions))
    if sys.argv[1] == "website":
        make_website(submission)
    elif sys.argv[1] == "comments":
        make_comments(submission)
    else:
        sys.exit("Invalid value for argv[1]: {sys.argv[1]}")
else:
    with ThreadPoolExecutor() as executor:
        executor.map(make_submission, submissions)
