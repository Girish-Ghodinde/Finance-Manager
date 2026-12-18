# Finance Manager

A simple Python console app to track expenses and manage your monthly budget.

## Features
- Add and delete expenses (date, amount, category, note)
- View expenses for any month
- Monthly summary: total, per-category breakdown, budget remaining
- Budget warnings at 80% and 100%
- Data saved locally in `expenses.json` (not uploaded to GitHub)
- Recovers safely if the data file gets corrupted

## Run
Requires Python 3.8+. No packages to install.

```bash
python finance_manager.py
```

## Upload to GitHub
```bash
git init
git add .
git commit -m "Add Finance Manager"
git branch -M main
git remote add origin https://github.com/<your-username>/finance-manager.git
git push -u origin main
```
