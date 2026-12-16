# Data model

Tables delivered so far, by roadmap phase. Full column list: the table scripts `tools/dataverse/phase*_tables.py` and the solution in `solutions/OpenProject365/src`.

## Phase 1 – Master data, resources, settings

```mermaid
erDiagram
    account ||--o{ op365_item : "default supplier"
    account ||--o{ op365_itemsupplier : supplier
    account ||--o{ op365_supplierdocument : "supplier (parental)"
    op365_item ||--o{ op365_itemsupplier : "item (parental)"
    systemuser |o--o{ op365_resource : user
    contact |o--o{ op365_resource : "contact (external resource)"
    account |o--o{ op365_resource : "supplier (read-only)"
    op365_resource ||--o{ op365_resourcecost : "resource (parental)"
    op365_resource |o--o{ op365_absence : "resource (empty = company closure)"
```

| Table | Primary column | Alternate key | Notes |
|---|---|---|---|
| `account` (std) | name | – | + IsCustomer, IsSupplier, CustomerType, VatNumber, TaxCode, SupplierStatus, SupplierCategory, Pec, Iban, Language, PaymentTerms, ExpiredDocs, ExpiringDocs, Otd, Otif, Tco (supplier KPIs, decimal 0–100, read-only progress bars `OP365.ProgressField` on the Supplier form, `tools/dataverse/supplier_kpis.py`) |
| `contact` (std) | fullname | – | + IsDecisionMaker |
| `op365_item` | Name | Code | Code, Category, Uom, UnitCost, DefaultSupplierId, Notes |
| `op365_itemsupplier` | Name | ItemId + SupplierId | SupplierCode, Price, LeadTimeDays, MinimumLot, Notes |
| `op365_supplierdocument` | Description | – | DocumentType, Number, IssueDate, ExpiryDate, ExternalUrl, File, Notes; review: statuscode Approved (1) / Pending Review / Rejected, ExpiryStatus (Valid, Expiring, Expired, Replaced), ExpiryNotice, FromPortal, ReviewedById, ReviewedOn, ReviewNote; SharePointUrl (URL, link to the file once the flow File approved supplier documents moved it to SharePoint) |
| `op365_resource` | Name | – | Role, HourlyCost (secured), UserId, WeeklyHours (0–80), WorkingDays (multi-choice); external resources (`tools/dataverse/external_resources.py`): ContactId (the supplier's person, never together with UserId), SupplierId (read-only, the contact's Company Name) |
| `op365_resourcecost` | Name | ResourceId + ValidFrom | ValidFrom, HourlyCost (secured) |
| `op365_absence` | Name | – | AbsenceType, FromDate, ToDate, Hours, Notes |

All custom tables are user-owned, with notes and auditing enabled. Choice values start at 365000000.

Account contactcount and spend, Item usagecount and spend are filled from Phase 4.

### Company settings (environment variables)

Company-wide settings are environment variables of the solution, created by `tools/dataverse/settings_env.py` (they replaced the single-row table `op365_settings`). The definitions carry only the default; each environment has its own current value. The plugins read the current value, else the default (`Settings.cs`).

| Schema name | Type | Default | Read by |
|---|---|---|---|
| `op365_TimeApprovalEnabled` | Yes/No | yes | Submit of time entries |
| `op365_PurchaseRequestThreshold` | Number | – | Submit of purchase requests (Above Threshold) |
| `op365_PurchasingApprover` | Text (User Name or primary email) | – | Second-level approval of purchase requests, decision of supplier invoices |
| `op365_SupplierEmailTemplates` | JSON: message → supplier Language → template title, plus `default` language | the templates of `supplier_email_templates.py` | Expiry e-mails to suppliers (`SupplierMailer`, `EmailTemplates.Pick`) |
| `op365_SupplierEmailSender` | Text (queue name or e-mail address) | – | Sender of the e-mails to suppliers; empty = no e-mails |
| `op365_SupplierProgressUpdates` | Yes/No | no | Supplier portal: yes lets suppliers update the progress % of the leaf WBS nodes of their scope (`WbsNodePortalGuard`); stamped on read into Project Supplier *Can Update Progress* (`ProjectSupplierFlags`) |

Supplier documents (`tools/dataverse/supplier_documents.py`): a document created in the app is Approved, one created by the portal (calling user `# Portals-<site>`) is Pending Review. `SupplierDocumentValidate` blocks hand-made status changes and portal changes to approved documents (a portal change to a rejected one sends it back to Pending Review), `SupplierDocumentDelete` blocks portal deletes of approved documents, `SupplierDocumentAlerts` keeps ExpiryStatus (an approved renewal of the same type replaces the older document) and the account counters ExpiredDocs/ExpiringDocs (approved documents only) and notifies the account owner of a document to review. Custom APIs: `op365_DecideSupplierDocument` (bound; Approve, Note required to reject) and `op365_UpdateDocumentExpiry` (unbound; outputs Count and Sent), called every day at 06:00 by the **Daily document expiry** flow: it refreshes the statuses and sends each approved document's Expiring and Expired e-mails once (Account e-mail template instantiated for the account, regarding the document, sent from the queue; Expiry Notice records it and is cleared when the expiry date changes).

## Phase 2 – Projects, team, WBS, baselines

```mermaid
erDiagram
    account ||--o{ op365_project : customer
    systemuser |o--o{ op365_project : "project manager"
    op365_project ||--o{ op365_projectmember : "parental"
    systemuser ||--o{ op365_projectmember : user
    op365_project ||--o{ op365_wbsnode : "parental"
    op365_wbsnode |o--o{ op365_wbsnode : "parent node"
    op365_resource |o--o{ op365_wbsnode : "owner resource"
    op365_project ||--o{ op365_wbsdependency : "parental"
    op365_wbsnode ||--o{ op365_wbsdependency : "predecessor / successor"
    op365_wbsnode ||--o{ op365_wbsallocation : "parental"
    op365_resource ||--o{ op365_wbsallocation : resource
    op365_project ||--o{ op365_baseline : "parental"
    op365_baseline ||--o{ op365_baselinenode : "parental"
    op365_wbsnode |o--o{ op365_baselinenode : "wbs node"
```

| Table | Primary column | Alternate key | Notes |
|---|---|---|---|
| `op365_project` | Name (required) | Code | Code: optional autonumber PRJ-###### (typed codes still allowed). CustomerId, ProjectManagerId, StartDate, EndDate, ContractValue, Description, BudgetTotal, ActualCost, CommittedCost, ProgressPct. Status reasons: Offer, In Progress, Suspended (active), Closed (inactive) |
| `op365_projectmember` | Name (user name) | ProjectId + UserId | ProjectRole (Manager, Contributor, Reader), HourlyRate |
| `op365_wbsnode` | Name | – | ParentId (hierarchical), Code, OwnerResourceId, BudgetHours, BudgetLabour, BudgetMaterials, BudgetOther, BudgetTotal, ProgressPct, StartDate, EndDate, SortOrder, ActualHours |
| `op365_wbsdependency` | Name (pred → succ) | PredecessorId + SuccessorId | ProjectId, DependencyType (Finish-to-Start), LagDays |
| `op365_wbsallocation` | Name | WbsNodeId + ResourceId | Hours (> 0) |
| `op365_baseline` | Name | – | ProjectId, IsReference, Description |
| `op365_baselinenode` | Name | – | BaselineId, WbsNodeId, Code, BudgetHours, BudgetTotal, StartDate, EndDate |
| `account` (std) | – | – | + ProjectCount, ContractValueTotal |

**Totals are plugin-maintained columns, not rollup columns**: they are current right after each save (rollups refresh asynchronously) and follow one rule shared with the PCF controls. ActualCost and ActualHours are filled from Phase 3, CommittedCost in Phase 4.

A table can have only one cascading parent, so the Predecessor, Successor and Parent Node lookups only remove the link on delete; the `WbsNodeDelete` plugin deletes the dependencies and the subtree of a deleted node.

### Plugins and Custom API (`src/plugins`)

| Class | Trigger | Does |
|---|---|---|
| ResourceDefaults | Resource create (pre) | WeeklyHours 40 and Monday-Friday when empty |
| ResourceLink | Resource create, update of User/Contact/Supplier (pre) | User or Contact, never both; the contact's Company Name must be a supplier; one active resource per contact; SupplierId = the contact's Company Name |
| ResourceCostSync | Resource Cost create/update/delete (post) | Resource HourlyCost = cost with the latest Valid From not in the future |
| ProjectSync | Project create/update/delete (post) | Project manager becomes a Manager member; customer ProjectCount and ContractValueTotal |
| ProjectMemberName / ProjectMemberSync | Project Member create (pre) / create, update, delete (post) | Name = user; user added to or removed from the project access team of the role |
| WbsNodeBudget | WBS Node create/update (pre) | BudgetTotal = labour + materials + other |
| WbsNodeRollup | WBS Node create/update/delete (post) | Project BudgetTotal (sum) and ProgressPct (leaf progress weighted by budget, then hours, else average) |
| WbsNodeDelete | WBS Node delete (pre-validation) | Deletes dependencies and child nodes |
| WbsDependencyValidate | WBS Dependency create/update (pre) | Same project, no self link, no cycle; sets ProjectId and Name |
| BaselineReference | Baseline create/update (post) | Only one reference baseline per project |
| SaveBaseline | Custom API `op365_SaveBaseline` bound to Project (inputs Name, KeepReference; output BaselineId) | Copies budget and dates of the active WBS nodes into a new (reference) baseline |

A resource cost whose Valid From is in the future becomes current only at its next change; a daily flow in a later phase will refresh it.

### Code components (`src/pcf`)

Both are React virtual controls on the Fluent UI v9 platform library, bound to the WBS Nodes subgrid of the Project form; they read nodes, dependencies and baselines through the Web API. Strings are in `.resx` (1033).

| Control | Tab | Features |
|---|---|---|
| `OP365.WbsTreeGrid` | WBS | Expandable tree ordered by Sort Order then outline code; inline edit of dates, hours, budget parts and progress on leaf nodes; rolled-up totals on parent nodes; new node / new child node |
| `OP365.GanttChart` | Gantt | Week / month / quarter scale; summary and task bars with progress; finish-to-start arrows; critical path computed client-side (`shared/cpm.ts`); bars pushed by dependencies shown dashed; baseline dropdown (reference baseline preselected); today line |

## Phase 3 – Execution: time, materials, actuals

```mermaid
erDiagram
    op365_project ||--o{ op365_timeentry : "parental"
    op365_wbsnode |o--o{ op365_timeentry : "wbs node"
    op365_resource ||--o{ op365_timeentry : "resource (restrict)"
    systemuser |o--o{ op365_timeentry : "decided by"
    op365_project ||--o{ op365_materialusage : "parental"
    op365_wbsnode |o--o{ op365_materialusage : "wbs node"
    op365_item |o--o{ op365_materialusage : item
    account |o--o{ op365_materialusage : supplier
```

| Table | Primary column | Notes |
|---|---|---|
| `op365_timeentry` | Name (resource + date, set by plugin) | ProjectId, WbsNodeId, ResourceId, EntryDate, Hours (0–24), Notes, Cost (secured), Revenue, SubmittedOn, DecidedById, DecidedOn, DecisionNote. Status reasons: Draft, Submitted, Approved, Rejected |
| `op365_materialusage` | Description | ProjectId, WbsNodeId, ItemId, SupplierId, UsageDate, Quantity, Uom, UnitCost (secured), TotalCost (secured) |
| `op365_project` (+) | – | ActualHours; ActualCost now filled |
| `op365_wbsnode` (+) | – | ActualCost; ActualHours now filled |

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Submitted: Submit (op365_SubmitTimeEntries)
    Rejected --> Submitted: Submit
    Draft --> Approved: Submit, time approval off in Settings
    Submitted --> Approved: Approve (op365_DecideTimeEntries)
    Submitted --> Rejected: Reject + note
```

Actuals count **approved** hours and costs plus all material usage. Time is entered only on **In Progress** projects; submitted and approved entries are locked.

### Plugins and Custom API (Phase 3)

| Class | Trigger | Does |
|---|---|---|
| TimeEntryValidate | Time Entry create/update (pre) | Status only through the APIs, except the supplier portal (caller `# Portals-<site>`), which may only submit Draft/Rejected entries (Approved at once when approval is off; one notification to the project managers per batch of 10 minutes); portal entries need an external resource and a WBS node in the scope of an Active project supplier of the resource's supplier; project = project of the WBS node when empty; submitted/approved locked; resource = caller's resource; project In Progress; WBS node of the project; Cost = hours × hourly cost valid on the date; Revenue = hours × member hourly rate; Name |
| TimeEntryDelete | Time Entry delete (pre) | Submitted and approved entries cannot be deleted (except with the project) |
| MaterialUsageValidate | Material Usage create/update (pre) | Project In Progress; WBS node of the project; description and unit from the item; unit cost = supplier price, else item cost; TotalCost |
| ActualsRollup | Time Entry and Material Usage create/update/delete (post) | ActualHours and ActualCost of the WBS nodes and the project |
| SubmitTimeEntries | Custom API `op365_SubmitTimeEntries` (TimeEntryIds → Count) | Own entries (any for administrators) to Submitted, or Approved when approval is off; in-app notification to the project managers |
| DecideTimeEntries | Custom API `op365_DecideTimeEntries` (TimeEntryIds, Approve, Note → Count) | Project managers and administrators approve or reject (note required); in-app notification to the resource's user; rejected entries of external resources: e-mail `TimeEntriesRejected` to the contact (supplier e-mail templates and queue) |
| GetLabourCost | Custom API function `op365_GetLabourCost` (ResourceId, Date → HourlyCost) | Hourly cost valid on a date, under the caller's column security |

### Code components (Phase 3)

| Control | Where | Features |
|---|---|---|
| `OP365.WeeklyTimesheet` | Dashboard **Timesheet** | Week grid of the current user by project / task, inline hours, add line, status badges, daily and weekly totals against weekly hours, Submit week |
| `OP365.TimeApproval` | Dashboard **Time Approval** | Submitted entries by resource and week with project split, select groups or single entries, Approve, Reject with note |
| `OP365.ResourceLoad` | Dashboard **Resource Load** | Heatmap resource × week: WBS allocations spread over working days against weekly hours minus absences and closures; 4–26 weeks; hours on undated nodes shown apart |
| `OP365.CostSummary` | Project form, **Costs** tab (bound to Actual Cost) | Contract, budget, actual (labour / materials), estimate at completion, margin; budget vs actual by top-level WBS branch |

## Phase 4 – Purchasing

```mermaid
erDiagram
    op365_project ||--o{ op365_purchaserequest : parental
    op365_purchaserequest ||--o{ op365_purchaserequestline : lines
    op365_purchaserequest |o--o{ op365_rfq : "RFQ"
    op365_rfq ||--o{ op365_rfqinvitation : "suppliers"
    op365_rfqinvitation ||--o{ op365_rfqquote : "price per line"
    op365_rfq |o--|| op365_purchaseorder : "award"
    op365_purchaserequest |o--o{ op365_purchaseorder : "direct order"
    op365_purchaseorder ||--o{ op365_purchaseorderline : lines
    op365_purchaseorder ||--o{ op365_goodsreceipt : receipts
    op365_goodsreceipt ||--o{ op365_goodsreceiptline : lines
    op365_goodsreceiptline |o--o| op365_materialusage : "actual cost"
    op365_purchaseorder |o--o{ op365_supplierinvoice : invoices
    op365_supplierinvoice ||--o{ op365_supplierinvoiceline : lines
    account ||--o{ op365_purchaseorder : supplier
    op365_project ||--o{ op365_projectsupplier : "parental"
    account ||--o{ op365_projectsupplier : "supplier (restrict)"
    op365_projectsupplier }o--o{ op365_wbsnode : "WBS scope (N:N)"
```

| Table | Number | Notes |
|---|---|---|
| `op365_purchaserequest` | PR-##### | Project, WBS node, preferred supplier, requester, current approver, estimated amount, above threshold, approval level. Status: Draft, Submitted, Approved, Rejected, Cancelled, Ordered |
| `op365_purchaserequestline` | – | Item, quantity, unit, estimated price and amount |
| `op365_rfq` | RFQ-##### | Request, deadline, winning invitation, purchase order. Status: Draft, Sent, Awarded, Cancelled |
| `op365_rfqinvitation` | – | Supplier, email, delivery days, quoted amount, responded on. Status: To Invite, Invited, Responded, Declined |
| `op365_rfqquote` | – | Price for one request line from one invitation (the first quote sets the invitation to Responded) |
| `op365_purchaseorder` | PO-##### | Supplier, delivery place, total, received, supplier confirmed. Status: Draft, Sent, Confirmed, Received, Cancelled |
| `op365_purchaseorderline` | – | Item, WBS node, quantity, price, amount, received quantity |
| `op365_goodsreceipt` (+ lines) | GR-##### | Delivery note number and date; each line creates the material usage on the project (actual cost) |
| `op365_supplierinvoice` (+ lines) | INV-##### | Passive invoice container (uploaded on the supplier portal and read from FatturaPA XML or by AI Builder, or recorded by hand; SDI later). Status: Draft, To Review, Approved, Rejected. Extraction Status (Pending, Ready, To Check, Blocked) and Payment Status (Not Paid, Scheduled, Partially Paid, Paid) |
| Account, Item, Project (+) | – | Supplier spend and contact count; item usage count and spend; project committed cost |
| `op365_projectsupplier` | – | Supplier working on a project (`tools/dataverse/project_suppliers.py`): Project (parental), Supplier, Role, Can Update Progress (read-only, filled on read). Status: Active, Invited. Key Project + Supplier. N:N `op365_projectsupplier_wbsnode` = the WBS nodes the supplier sees on the portal (a node always brings its branch) |

```mermaid
stateDiagram-v2
    direction LR
    state "Purchase request" as PR {
      [*] --> Draft
      Draft --> Submitted: Submit
      Submitted --> Approved: PM approves (≤ threshold) / purchasing approver (> threshold)
      Submitted --> Rejected: Reject + note
      Rejected --> Submitted: Submit
      Approved --> Ordered: Create RFQ → Award, or Create Order
    }
    state "Purchase order" as PO {
      [*] --> D: Draft
      D --> Sent: Send (lines locked)
      Sent --> Confirmed: Confirm
      Confirmed --> Received: receipts cover all lines
    }
```

Committed cost of a project = open order amounts not yet received; actual cost comes from the goods receipts (material usage). Purchasing works only on **In Progress** projects.

### Plugins and Custom API (Phase 4)

| Custom API | Does |
|---|---|
| `op365_SubmitPurchaseRequest` / `DecidePurchaseRequest` / `CancelPurchaseRequest` | Two-level approval with the Settings threshold; in-app notifications |
| `op365_CreateRfq` / `SendRfq` / `AwardRfq` / `CancelRfq` | RFQ from an approved request (preferred + item suppliers), send, award one responding supplier → draft purchase order |
| `op365_CreatePurchaseOrder` | Direct order to the preferred supplier |
| `op365_SetPurchaseOrderStatus` | Draft / Sent / Confirmed / Cancelled |
| `op365_RegisterGoodsReceipt` / `CancelGoodsReceipt` | Receipt of order lines (`guid=qty`), material usage created/removed |
| `op365_DecideSupplierInvoice` | Approve or reject (note) a supplier invoice |
| `op365_SendTimeReminders` | Daily reminder to resources with missing hours (skips company closures); called by the **Daily time reminder** cloud flow |

Validation plugins lock records outside their editable status and keep the totals (request, quote, order, invoice, project committed, supplier and item spend) in sync.

Project suppliers (`ProjectSuppliers.cs`): `RfqInvitationProjectSupplier` (an invitation that becomes Invited creates the project supplier as Invited), `PurchaseOrderProjectSupplier` (an order that becomes Sent, Confirmed or Received makes it Active and adds the WBS nodes of its lines; cancelling keeps it), `ProjectSupplierScope` (Associate of the N:N, registered on all tables: adds the descendants of the added nodes), `WbsNodeSupplierScope` (a node created or moved under a scope node joins that scope), `ProjectSupplierName` (Name = Project - Supplier), `ProjectSupplierFlags` (Retrieve/RetrieveMultiple: Can Update Progress = `op365_SupplierProgressUpdates`) and `WbsNodePortalGuard` (portal callers may change only the progress % of leaf nodes, 0–100, when the variable is yes). `tools/dataverse/backfill_project_suppliers.py` creates the rows of the orders and invitations sent before the table.

### Code component and commands (Phase 4)

| Item | Where | Features |
|---|---|---|
| `OP365.QuoteComparison` | RFQ form | Line × supplier price grid, best price per line and best total, delivery days, Award button |
| Ribbon buttons (`tools/dataverse/ribbon.py`) | Request, RFQ, Order, Receipt, Invoice forms | One button per Custom API, enabled only in the statuses where it applies (`op365_/scripts/purchasing.js`, dialogs `op365_/pages/decision.html` and `receipt.html`) |
| Dashboard **Spend** | Purchasing area | Spend by supplier, by project, orders by status, open orders, invoices to review |

## Sourcing agent

Table created by `tools/dataverse/sourcing_agent.py`; rules in `ProposalLogic.cs`, plugins and Custom APIs in `Sourcing.cs`. See the [manual](en/sourcing-agent.md) and [ADR 0003](adr/0003-sourcing-agent-proposals.md).

### Table `op365_agentproposal` (Agent Proposal)

User-owned, notes and auditing on. Parental relationship from Project, so the project access teams see the proposals of their projects. Choice values start at 365000000 in the order shown.

| Column | Type | Notes |
|---|---|---|
| `op365_name` | Text (400) | Primary name; default "{Action Type} – {record}" |
| `op365_kind` | Choice | Proposal, Insight, Log. Fixed at create |
| `op365_actiontype` | Choice | Source via RFQ, Direct Order, Award RFQ, Approve Invoice, Reject Invoice, Invite Supplier, Supplier Reminder, Compliance Alert, Budget Alert, Late Delivery, Consolidation, New Supplier Needed. Fixed at create |
| `op365_projectid` (parental), `op365_purchaserequestid`, `op365_rfqid`, `op365_invitationid`, `op365_purchaseorderid`, `op365_supplierinvoiceid`, `op365_supplierid`, `op365_decidedbyid` | Lookups | Optional; typed lookups instead of a polymorphic regarding |
| `op365_rationale` | Memo (4000) | Written by the agent |
| `op365_evidence` | Memo (100000) | Analysis output (JSON); column-secured, in **OP365 Cost Visibility** |
| `op365_payload` | Memo (4000) | Inputs of the action (JSON: `supplierIds`, `deadline`, `supplierId`, `contactId`, `note`) |
| `op365_amount`, `op365_estimatedsaving` | Currency | |
| `op365_dedupkey` | Text (200) | `table:id:action` of the first lookup set (request, RFQ, invitation, order, invoice, supplier, project); an active row with the same key is refused |
| `op365_expireson` | Date | Proposals only: creation date plus `op365_SourcingProposalExpiryDays` (the plugin sets it) |
| `op365_decidedon`, `op365_decisionnote`, `op365_resultid`, `op365_error` | Date and time, memo (2000), text, memo (2000) | Written by the Custom APIs; the Decision Note is the only editable column |

Status reasons: active **Pending** (1, default), **Open** (365000000), **Failed** (365000001); inactive **Executed** (2, default), **Rejected** (365000002), **Expired** (365000003), **Superseded** (365000004), **Acknowledged** (365000005), **Done** (365000006). `AgentProposalValidate` sets the initial status from the kind and refuses direct status changes.

Views: Open Agent Proposals (default), Agent Insights, Agent Log, My Agent Decisions. Form **Agent Proposal**; subgrid **Agent Proposals** on the Project form.

### Plugins and Custom API (sourcing agent)

| Component | Does |
|---|---|
| `AgentProposalValidate` (Create, Update; PreOperation) | Initial status, Dedup Key, Expires On, default name; refuses duplicates, direct status changes, edits other than the Decision Note and edits of the Decision Note once the proposal is decided |
| `AgentProposalNotify` (Create; PostOperation) | In-app notification "New agent proposal" to the project managers, for a Proposal with a project; never fails the create |
| `op365_DecideAgentProposal` (bound; Approve, Note, DecidedBy; outputs Status, ResultId) | Approve or reject a proposal, acknowledge an insight. `DecidedBy` only from the caller named in `op365_SourcingAgentUser`. Checks that the decider may decide, that the target is still valid (else Superseded; also when a Source via RFQ or Direct Order request already has a non-cancelled RFQ or order), then runs the action impersonating the decider. A failing action rolls back the call |
| `op365_RetryAgentProposal` (bound) | Failed → Pending, clears Error, new Expires On; whoever can decide the proposal |
| `op365_ExpireAgentProposals` (unbound; output Count) | Pending past Expires On → Expired; called by the daily flow |
| `op365_RecordProposalError` (unbound; ProposalId, Error, DecidedBy) | Marks a Pending proposal Failed after a failed approved action. The decider is resolved as in `op365_DecideAgentProposal` (`DecidedBy` only from, and required of, the sourcing agent user) and must be allowed to decide the proposal |
| `op365_SourcingSuggestSuppliers` (bound to purchase request; output Result) | Read-only, with the caller's privileges. JSON of the candidate suppliers (preferred, item suppliers and default suppliers of the items, suppliers of the items' category), best first: score, lines covered, price index, lead time, answer rate, reasons; inactive, blocked or with expired documents listed last as not eligible. Rules in `SourcingLogic.cs` |
| `op365_SourcingProposeRoute` (bound to purchase request; input Rationale; outputs Route, ProposalId) | The write tool of the sourcing agent. Refused while `op365_SourcingAgentEnabled` is No. Recomputes the route and creates, with the caller's privileges, the agent proposal (Kind Proposal, action type and payload of the route, Evidence = Result, Amount, project, request, supplier of a direct order), or the insight New Supplier Needed for `NoSupplier`; nothing for `NotApplicable` (ProposalId empty) |
| `op365_SourcingRouteRequest` (bound to purchase request; outputs Route, ActionType, Payload, Result) | Read-only. Route `SourceViaRfq` (best `op365_SourcingMinQuotes` suppliers, deadline in 7 days), `DirectOrder` (amount within `op365_SourcingDirectOrderLimit` and a supplier sells every line), `NoSupplier` or `NotApplicable` (not approved, or already has an RFQ or order). Payload is the proposal payload; Result the whole analysis (proposal Evidence) |

Flows: **Agent proposal approval** (Teams adaptive card) and **Daily agent proposal expiry** (06:30), connection references `op365_teams` and `op365_dataverse_agent` (the agent application user, used only by the approval flow) for the approval, `op365_dataverse` for the expiry. Settings: the eight `op365_Sourcing*` variables ([Administration](en/administration.md#company-settings)).

## Security

| Component | Content |
|---|---|
| OP365 Administrator | Organization-level Create, Read, Write, Delete, Append, Append To, Assign, Share on Account, Contact and all F1 tables |
| OP365 User | Organization-level Read and Append To on the same tables (writes come with the project tables in F2-F4) |
| OP365 Cost Visibility | Column security profile: read/create/update of `op365_hourlycost` on Resource and Resource Cost |
| OP365 Administrator (F2) | Organization-level full access on Project and its child tables |
| OP365 User (F2) | User-level Read, Write, Append, Append To, Share on Project; User-level Create, Read, Write, Delete, Append, Append To on the child tables. Projects become visible through the access teams |
| OP365 Administrator (F3) | Organization-level full access on Time Entry and Material Usage |
| OP365 User (F3) | User-level Create, Read, Write, Delete, Append, Append To on Time Entry and Material Usage |
| OP365 Cost Visibility (F3) | + Time Entry Cost, Material Usage Unit Cost and Total Cost |
| OP365 Administrator (F4) | Organization-level full access on the purchasing tables |
| OP365 User (F4) | User-level access on the purchasing tables; supplier invoices Read and Append To only |
| OP365 Cost Visibility (F4) | + supplier and item spend |
| OP365 Cost Visibility (accounts) | + `op365_iban` on Account (supplier and customer IBAN) |
| OP365 Buyer | Organization-level Read on Project and its child tables; Create, Read, Write, Delete, Append, Append To on purchase requests (and lines), RFQs, invitations, quotes, orders (and lines), goods receipts (and lines), Account and Contact; supplier invoices Read and Append To; Agent Proposal Read, Write, Append, Append To. `Rules.IsBuyer` makes `Purchasing.EnsureManager` accept it |
| OP365 Sourcing Agent | Application user only. Organization-level Read on project, purchasing, invoice and master data tables; Read and Append To on the lookup targets of the proposal; Create, Read, Append on Agent Proposal |
| Agent Proposal | OP365 Administrator full access; OP365 User Read at basic level (the proposals of their projects through the access team) |
| OP365 Cost Visibility (sourcing) | + `op365_evidence` on Agent Proposal |
| Access team templates on Project | **OP365 Project Manager** (Read, Write, Append, Append To, Share), **OP365 Project Contributor** (Read, Append, Append To: members can log time and materials), **OP365 Project Reader** (Read). Templates are not solution components: the plugin creates them on first use in each environment |

OP365 roles are additive: every internal user also needs the standard **Basic User** role. Assign the Cost Visibility profile to administrators and project managers.

## App

Model-driven app **ProjectIQ** (`op365_OpenProject365`).

```mermaid
flowchart LR
  P[Projects] --> W[Work] --> PR[Projects] & MU[Material Usage]
  P --> T[Time] --> TS[Timesheet] & AP[Approvals] & TE[Time Entries]
  P --> PL[Planning] --> RL[Resource Load] & AB[Absences]
  U[Purchasing] --> PC[Procurement] --> RQ[Purchase Requests] & RF[RFQs] & PO[Purchase Orders] & GR[Goods Receipts] & IN[Supplier Invoices]
  U --> AN[Analysis] --> SP[Spend]
  M[Master Data] --> R[Records] --> C1[Customers] & C2[Suppliers] & C3[Contacts] & C4[Items] & C5[Resources]
  S[Settings] --> CO[Company] --> S1[Settings] & S2[Resource Costs] & S3[Project Members]
```

Account has two forms, **Customer** and **Supplier**; `op365_/scripts/account.form.js` (source in `src/webresources`) opens supplier-only accounts on the Supplier form and flags new records according to the chosen form.

Project form: Summary, WBS (WBS Tree Grid), Gantt (Gantt Chart and baselines), Costs (Cost Summary), Time, Materials, Team, Timeline, with the **Save Baseline** command (modern command, `op365_/scripts/project.form.js`). WBS Node form: General, Budget, Dependencies, Allocations; `op365_/scripts/wbsnode.form.js` limits Parent Node to the same project. Time Entry (main and quick create) and Material Usage forms: `op365_/scripts/execution.form.js` limits WBS Node to the selected project.

Views: All, In Progress, Offers, Suspended and Closed Projects, WBS Nodes by Project, Project Members, Customers with/without Projects, All Customers (default), Prospects, All/Active/Blocked Suppliers, Suppliers with Document Alerts, All Items, Active Resources, Absences, All / My Time Entries, Time Entries to Approve, Time Entries by Project, All Material Usage, Material Usage by Project, plus Quick Find on Account, Item, Time Entry and Material Usage.

## Recreating the schema

The scripts in `tools/dataverse` build the schema through the Dataverse Web API inside the `OpenProject365` solution. They are idempotent and read the `PAC_*` environment variables (client credentials of an application user). Run them in order, then export and unpack the solution:

```bash
python3 tools/dataverse/phase1_tables.py
python3 tools/dataverse/phase1_security.py
python3 tools/dataverse/phase1_views.py
python3 tools/dataverse/phase1_forms.py
python3 tools/dataverse/phase2_tables.py
python3 tools/dataverse/project_code_autonumber.py  # Code autonumber + seed 1: run once in EVERY environment (seed is not in the solution)
python3 tools/dataverse/phase2_security.py
python3 tools/dataverse/phase2_views.py
python3 tools/dataverse/phase3_tables.py
python3 tools/dataverse/phase3_security.py
python3 tools/dataverse/phase3_views.py
python3 tools/dataverse/phase4_tables.py
python3 tools/dataverse/phase4_security.py
python3 tools/dataverse/phase4_views.py
python3 tools/dataverse/timeline.py           # notes and activities
python3 tools/dataverse/documents.py          # SharePoint documents; SHAREPOINT_SITE_URL also sets the default site
dotnet build src/plugins/OpenProject365.Plugins -c Release
python3 tools/dataverse/plugins.py              # assembly, steps and Custom APIs of every phase
(cd src/pcf && npm ci) && tools/pcf/push.sh     # needs a pac auth profile on the environment
python3 tools/dataverse/phase2_forms.py
python3 tools/dataverse/phase3_forms.py
python3 tools/dataverse/phase4_forms.py
python3 tools/dataverse/phase4_dashboard.py
python3 tools/dataverse/flows.py              # connection reference + Daily time reminder (off)
python3 tools/dataverse/app.py                  # also publishes (views are read back in their published state)
python3 tools/dataverse/supplier_documents.py   # supplier document review and expiry columns, status reasons, views, form Review section
python3 tools/dataverse/supplier_email_templates.py  # default e-mail templates for suppliers (environment data: run in every environment)
python3 tools/dataverse/project_suppliers.py    # Project Supplier table + WBS scope N:N, form and subgrids (then plugins.py again)
python3 tools/dataverse/external_resources.py   # Contact and Supplier on Resource, form section, view (then plugins.py again)
python3 tools/dataverse/settings_env.py         # company settings environment variables; removes the former op365_settings table
python3 tools/dataverse/phase2_smoke.py         # end-to-end checks of the plugins, clean up after themselves
python3 tools/dataverse/phase3_smoke.py
python3 tools/dataverse/phase4_smoke.py
python3 tools/dataverse/seed_demo.py           # optional demo data (--clean removes it)
python3 tools/dataverse/seed_test.py           # optional large English test dataset (--clean removes it)
```

Ribbon buttons are solution XML: after export/unpack run `python3 tools/dataverse/ribbon.py`, pack and import into Dev.

Shared helpers: `meta.py` (columns, tables, lookups, keys, roles), `viewlib.py` (views), `formlib.py` (FormXml).
