# Polite scraping rules

## Before you scrape

- [ ] Read the site's terms and robots.txt; scrape only pages you are allowed to.
- [ ] Never scrape pages behind a login or personal data.
- [ ] Develop against a saved copy; hit the live page only when the parser works.

## While scraping

- [ ] One request at a time, at least one second apart.
- [ ] A clear User-Agent that names your project.
- [ ] A timeout on every request; check the status code.
- [ ] Stop on errors instead of retrying in a tight loop.

## After

- [ ] Save the raw HTML you parsed (for reproducibility).
- [ ] Note the date and time you scraped.
