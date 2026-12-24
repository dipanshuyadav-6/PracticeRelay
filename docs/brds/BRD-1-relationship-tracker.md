# BRD 1 — Relationship Tracker (Foundation)

| Field | Value |
|---|---|
| Product | PracticeRelay for a small business owner |
| Release | BRD 1 of 3 — Foundation |
| Version | 1.0 (draft) |
| Date | 19 Dec 2026 |
| Author | Dipanshu Yadav |
| Status | Draft for review |
| Next | [BRD 2 — Attention & Context](BRD-2-attention-and-context.md) |

---

## 1. Purpose

This document defines the smallest useful version of the product: a single place where a small business owner can see every customer and prospect, who they talk to there, and what has happened recently. It replaces scattered inboxes, notes and memory with one reliable record.

No intelligence is required in this release. Every later capability (prioritisation in BRD 2, AI assistance in BRD 3) depends on this record being complete, correct and easy to read, so it comes first.

## 2. Background and problem

The owner sells to dental practices. They manage roughly a dozen active accounts, each with one or two contacts, and a running history of emails, calls, meetings and internal notes.

Today the owner:

- Cannot see an account's full history in one place.
- Forgets who the right contact at a practice is, or what their role is.
- Loses track of when they last spoke to someone.
- Cannot easily tell prospects from paying customers.

## 3. Business objectives

| # | Objective | Measure of success |
|---|---|---|
| BO1 | One trustworthy record of every relationship | 100% of sample customers, contacts and interactions are loaded with no loss or duplication |
| BO2 | Find any account's history fast | Owner reaches an account's full timeline in 2 actions or fewer from the start screen |
| BO3 | Keep the record current with little effort | Logging a new interaction takes under 30 seconds |
| BO4 | See staleness at a glance | Every account shows "last contacted" and "days since last contact" |

## 4. Scope

### In scope
- Load the provided sample dataset (customers, contacts, interactions).
- List all accounts with status and last-contact information.
- View one account: its details, contacts and interaction timeline.
- Log a new interaction manually.
- Filter and search the account list.

### Out of scope (deferred)
- Ranking or recommending who to contact (BRD 2).
- Summaries, next-action suggestions or any AI (BRD 2 and BRD 3).
- Sending email or integrating with calendars, phone systems or mailboxes.
- Multiple users, login, permissions.
- Editing or deleting historical interactions.

## 5. Stakeholders and persona

| Role | Description |
|---|---|
| **Primary user: the owner** | Runs a small business, sells to and supports dental practices personally. Time-poor, not a CRM power user, works in short bursts between other tasks. |
| Reviewer (take-home) | Runs the product locally and judges product and engineering decisions. |

## 6. Assumptions

| # | Assumption |
|---|---|
| A1 | One user. No authentication is needed. |
| A2 | The sample dataset is the system of record. It is loaded once at start-up. |
| A3 | Each interaction belongs to exactly one account and one contact at that account. |
| A4 | Account status is either **prospect** or **customer**. |
| A5 | Interaction types are **email, call, meeting, note**. A note is internal and does not count as contact with the account. |
| A6 | **"Today" is configurable** and defaults to **1 Sep 2026**, the day after the last sample interaction. Against the real calendar date every account would look months stale, which makes the product meaningless. |

## 7. User stories

| ID | As the owner, I want to… | So that… |
|---|---|---|
| US1.1 | see all my accounts in one list | I know who I am dealing with |
| US1.2 | tell prospects from customers at a glance | I know which conversations are sales and which are service |
| US1.3 | see when I last spoke to each account | I notice relationships going quiet |
| US1.4 | open an account and see its contacts and roles | I talk to the right person |
| US1.5 | read an account's history newest-first | I remember where things stand |
| US1.6 | log a call, email, meeting or note in seconds | the record stays current |
| US1.7 | search by account or contact name | I find someone quickly |

## 8. Functional requirements

Priority uses MoSCoW: **M**ust, **S**hould, **C**ould.

### 8.1 Data loading
| ID | Requirement | Priority |
|---|---|---|
| FR1.1 | The system loads all customers, contacts and interactions from the sample dataset on first start. | M |
| FR1.2 | Loading is repeatable: running it twice does not create duplicates. | M |
| FR1.3 | Records that reference an unknown account or contact are rejected and reported, not silently dropped. | S |

### 8.2 Account list
| ID | Requirement | Priority |
|---|---|---|
| FR1.4 | Show every account with: name, status, number of contacts, last interaction date, last interaction type, days since last contact. | M |
| FR1.5 | "Last contact" ignores internal notes (see BR1.2). | M |
| FR1.6 | Sort by name, status, or days since last contact. Default: longest silence first. | M |
| FR1.7 | Filter by status (prospect / customer / all). | M |
| FR1.8 | Search by account name or contact name. | S |

### 8.3 Account detail
| ID | Requirement | Priority |
|---|---|---|
| FR1.9 | Show account name, status and date added. | M |
| FR1.10 | List contacts with name, role and email. | M |
| FR1.11 | Show the interaction timeline newest-first, with date, type, contact and notes. | M |
| FR1.12 | Visually distinguish internal notes from real contact. | S |
| FR1.13 | Filter the timeline by contact or by type. | C |

### 8.4 Logging an interaction
| ID | Requirement | Priority |
|---|---|---|
| FR1.14 | Log a new interaction with: contact (from the account's contacts), type, date (defaults to "today"), notes. | M |
| FR1.15 | Validate that contact, type and date are present and that the date is not in the future relative to "today". | M |
| FR1.16 | The new interaction appears immediately in the timeline and updates the account's last-contact fields. | M |

## 9. Business rules

| ID | Rule |
|---|---|
| BR1.1 | Days since last contact = "today" minus the date of the most recent email, call or meeting. |
| BR1.2 | Internal notes are shown in the timeline but never count as contact. *(Example: Riverbend's last note is 5 Aug, but the last real contact was 22 Jul.)* |
| BR1.3 | An account with no qualifying interactions shows "never contacted". |
| BR1.4 | Contacts belong to one account. A contact's email is unique. |

## 10. Data requirements

| Entity | Key attributes | Sample volume |
|---|---|---|
| Account (customer) | id, name, status, date added | 12 (5 customers, 7 prospects) |
| Contact | id, account, name, email, role | 15 |
| Interaction | id, account, contact, type, date, notes | 56 |

Relationships: an account has one or more contacts. An interaction belongs to one account and one contact.

## 11. Non-functional requirements

| ID | Category | Requirement |
|---|---|---|
| NFR1.1 | Setup | A reviewer can start the product with one documented command and sample data loads automatically. |
| NFR1.2 | Performance | Every screen loads in under 1 second with the sample data. |
| NFR1.3 | Usability | No training needed. The two core screens (list, detail) are self-explanatory. |
| NFR1.4 | Data integrity | No interaction can exist without a valid account and contact. |
| NFR1.5 | Privacy | Contact emails and interaction notes are never written to application logs. |
| NFR1.6 | Quality | Business rules BR1.1–BR1.3 are covered by automated tests. |
| NFR1.7 | Documentation | A README explains how to run it and the assumptions above. |

## 12. Acceptance criteria (using the sample data, "today" = 1 Sep 2026)

| # | Given / When | Then |
|---|---|---|
| AC1.1 | The product starts for the first time | 12 accounts, 15 contacts and 56 interactions are present |
| AC1.2 | The owner views the list sorted by silence | Willow Creek Dental (last contact 1 Apr) is near the top. Central Avenue Dentistry (31 Aug) is near the bottom |
| AC1.3 | The owner opens Riverbend Orthodontics | Last contact shows 22 Jul, not the 5 Aug internal note |
| AC1.4 | The owner opens Evergreen Dental Partners | Both contacts appear: Brian Chen (Owner) and Laura Stone (Operations Manager) |
| AC1.5 | The owner logs a call with Chris Evans at Parkview dated today | It appears at the top of Parkview's timeline and days-since-contact becomes 0 |
| AC1.6 | The owner filters to prospects | Exactly 7 accounts are shown |

## 13. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Sample data arrives with formatting problems | Wrong or missing records | Validate on load and report rejects (FR1.3) |
| Using the real date makes everything look stale | List is useless | Configurable "today" (A6) |
| Owner still has to read every timeline to decide what to do | Low value beyond a spreadsheet | Accepted for this release. BRD 2 addresses it |

## 14. What BRD 2 builds on

BRD 1 answers **"what has happened?"** It does not answer **"who needs me today, and why?"** BRD 2 adds that layer on top of this record without changing it.
