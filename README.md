# One-Read-A-Day
One long read a day: https://vksgaur.github.io/One-Read-A-Day/

## Publishing a page

Write the article as Markdown with a header block (title, date, category: History, Economics, Books, Ideas or Society), then run:

    python3 tools/publish.py article.md

The script builds `YYYY-MM-DD.html`, links it to the previous page, puts it on the home page as today's read and updates the counters.
