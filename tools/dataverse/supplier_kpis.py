"""Supplier KPIs on the Account (docs/en/master-data.md#supplier-kpis).

- columns On-Time Delivery (op365_otd), On-Time In-Full (op365_otif) and Total Cost of Ownership (op365_tco):
  decimal, 2 decimal places, from 0 to 100, entered by the buyer;
- section Supplier KPIs in the Summary tab of the Supplier form of the Account, after the Supplier section
  (patches the live form, so that the rest of the form stays as it is).
Idempotent; reads the PAC_* variables. Run translations.py afterwards.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from meta import col, create_columns, publish
import formlib
from formlib import section, use_ids

T = 'account'
create_columns({T: [
    col('decimal', 'Otd', 'On-Time Delivery',
        'Supplier KPI from 0 to 100: share of deliveries received by the promised date', min=0, maxv=100),
    col('decimal', 'Otif', 'On-Time In-Full',
        'Supplier KPI from 0 to 100: share of deliveries received by the promised date with the full quantity',
        min=0, maxv=100),
    col('decimal', 'Tco', 'Total Cost of Ownership',
        'Supplier KPI from 0 to 100: rating of the total cost of buying from the supplier (price, logistics, '
        'quality, service)', min=0, maxv=100),
]})

use_ids('op365-supplier-kpis')
KPIS = section(T, 'Supplier KPIs', ['op365_otd', 'op365_otif', 'op365_tco'])
f = formlib.S.get(formlib.API + f"systemforms?$select=formid,formxml&$filter=objecttypecode eq '{T}' and type eq 2 "
                  "and name eq 'Supplier'").json()['value'][0]
if 'name="supplier_kpis"' not in f['formxml']:
    head, tail = f['formxml'].split('<section name="supplier"', 1)
    end = tail.index('</section>') + len('</section>')
    xml = head + '<section name="supplier"' + tail[:end] + KPIS + tail[end:]
    formlib.ok(formlib.S.patch(formlib.API + f"systemforms({f['formid']})", json={'formxml': xml}),
               'form Account Supplier: Supplier KPIs section')
publish()
