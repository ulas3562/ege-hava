name: Ege hava durumu
on:
  schedule:
    - cron: "17 2 * * *"   # UTC; Türkiye saatiyle 05:17
  workflow_dispatch:
permissions:
  contents: read
  pages: write
  id-token: write
jobs:
  yayinla:
    runs-on: ubuntu-latest
    environment:
      name: github-pages
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: python hava.py
        env:
          PAGES_URL: https://${{ github.repository_owner }}.github.io/${{ github.event.repository.name }}
      - run: python ekonomi.py
        continue-on-error: true
        env:
          METAL_KEY: ${{ secrets.METAL_KEY }}
          PAGES_URL: https://${{ github.repository_owner }}.github.io/${{ github.event.repository.name }}
      - uses: actions/upload-pages-artifact@v3
        with:
          path: public
      - uses: actions/deploy-pages@v4
