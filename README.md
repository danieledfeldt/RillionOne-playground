# Rillion One API helper

This script lets you:

- fetch invoices from Rillion One
- send suppliers to Rillion One

Script file: `rillion_suppliers_sync.py`

## 1) Create `.env`

Create a file named `.env` in this folder:

```env
RILLION_BASE_URL=https://eu2.rillionone.com
RILLION_ORG_ID=your_org_id
RILLION_USERNAME=your_username_here
RILLION_PASSWORD=your_password_here
```

## 2) Run commands

### Fetch invoices

```bash
python3 rillion_suppliers_sync.py --action get-invoices --limit 10
```

### Send suppliers (XML)

```bash
python3 rillion_suppliers_sync.py --action put-suppliers --input suppliers.sample.xml
```

### Try GET suppliers (if tenant supports it)

```bash
python3 rillion_suppliers_sync.py --action get-suppliers
```

## 3) Use another env file (optional)

```bash
python3 rillion_suppliers_sync.py --action get-invoices --env-file .env.prod
```

## Notes

- The script now reads credentials/settings from env only.
- `PUT /suppliers` is the documented supplier write endpoint.
- Some environments may return `405` for `GET /suppliers`.
