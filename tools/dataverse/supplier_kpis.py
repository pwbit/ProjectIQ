"""Supplier KPIs on the Account (docs/en/master-data.md#supplier-kpis).

- columns On-Time Delivery (op365_otd), On-Time In-Full (op365_otif) and Total Cost of Ownership (op365_tco):
  decimal, 2 decimal places, from 0 to 100, entered by the buyer;
- section Supplier KPIs in the Summary tab of the Supplier form of the Account, after the Supplier section:
  three columns, labels above the fields, each KPI drawn as a read-only progress bar by the OP365.ProgressField
  code component (values come from imports, flows or the API; patches the live form, so that the rest of the form
  stays as it is).
Idempotent; reads the PAC_* variables. Run translations.py afterwards.
"""
import os, re, sys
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

use_ids('op365-supplier-kpis-bars')  # new ids: the cells of the first layout had other roles
BAR = 'op365_OP365.ProgressField'
KPIS = section(T, 'Supplier KPIs', [('field', 'op365_otd!', BAR), ('field', 'op365_otif!', BAR), ('field', 'op365_tco!', BAR)],
               columns=3)
KPIS = KPIS.replace('<section name="supplier_kpis" ', '<section name="supplier_kpis" celllabelposition="Top" ', 1)
DESCRIPTIONS = ''.join(formlib._descriptions)
formlib._descriptions.clear()

f = formlib.S.get(formlib.API + f"systemforms?$select=formid,formxml&$filter=objecttypecode eq '{T}' and type eq 2 "
                  "and name eq 'Supplier'").json()['value'][0]
xml = f['formxml']
# drop an earlier version of the section and the code component bindings of its fields
xml = re.sub(r'<section name="supplier_kpis".*?</section>', '', xml, flags=re.S)
xml = re.sub(r'<controlDescription forControl="([^"]+)">(?:(?!</controlDescription>).)*?<datafieldname>op365_(?:otd|otif|tco)'
             r'</datafieldname>.*?</controlDescription>', '', xml, flags=re.S)
head, tail = xml.split('<section name="supplier"', 1)
end = tail.index('</section>') + len('</section>')
xml = head + '<section name="supplier"' + tail[:end] + KPIS + tail[end:]
if '<controlDescriptions>' in xml:
    xml = xml.replace('<controlDescriptions>', '<controlDescriptions>' + DESCRIPTIONS, 1)
elif '<controlDescriptions />' in xml:
    xml = xml.replace('<controlDescriptions />', '<controlDescriptions>' + DESCRIPTIONS + '</controlDescriptions>', 1)
else:
    xml = xml.replace('</form>', '<controlDescriptions>' + DESCRIPTIONS + '</controlDescriptions></form>', 1)
formlib.ok(formlib.S.patch(formlib.API + f"systemforms({f['formid']})", json={'formxml': xml}),
           'form Account Supplier: Supplier KPIs section (progress bars)')
publish()
