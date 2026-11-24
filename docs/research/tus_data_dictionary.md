# TUS 2024 — data dictionary

Source: MoSPI TUS 2024 (Jan–Dec 2024), NSO Schedule 10.6. Field names/codes below are
from the official data layout (`Data_Layout_TUS_2024.xlsx`, `NMDS_2.0_TUS.xlsx`) as
served on the MoSPI NADA catalog (DDI-IND-NSO-TUS-2024-24); detailed 3-digit activity
descriptions are in `Codes_for_Blocks_Sch_10.6.xlsx`. **Unit microdata is NOT present
in this checkout** — only the published tables 6.1/7.1 are extracted (see the seed).

## Microdata files (from NADA DDI)

| File | Cases | Variables | Content |
|---|---|---|---|
| `tus106PER` (person/activity) | 10,211,478 | 41 | one row per activity in a time slot |
| `tus106HH` (household) | 139,489 | 37 | one row per sample household |

## Key variables (person file)

- Identification/geography: `FSU_Serial_No`, `Sector`, `NSS_Region`, `District`,
  `Stratum`, `Sub_Stratum`, `Sub_Round`, `FOD_Sub_Region`, `Sample_HH_No`.
- Roster: `Person_Serial_No`, `Gender`, `Age`, `Principal_Activity_Status`,
  `NIC_Industry_Code` (2-digit NIC 2008).
- Diary (per slot): `Day_of_Week`, `Type_of_Day`, `Activity_Serial_No`, `Time_From`,
  `Time_To`, `Multiple_Activity_Flag`, `Simultaneous_Activity_Flag`,
  `Major_Activity_Flag`, `Activity_Code_3Digit`, `Activity_Location`,
  `Unpaid_Paid_Status`, `Enterprise_Type`.
- Design: `NSC`, `MULT`.

## Activity classification (ICATUS-2016-aligned, 9 major divisions)

1 Employment and related activities (110–182) · 2 Production of goods for own final use
(211–250) · 3 Unpaid domestic services for household members (311–390) · 4 Unpaid
caregiving services for household members (411–490) · 5 Unpaid volunteer/trainee and
other unpaid work (511–590) · 6 Learning (611–690) · 7 Socializing/communication/
community/religious (711–790) · 8 Culture, leisure, mass-media, sports (811–890) ·
9 Self-care and maintenance (911–990).

## Paid/unpaid status (`Unpaid_Paid_Status`) — the key paid-vs-unpaid field

01–12 = not for payment (self-care 01, care for household members 02, other services for
own consumption 03, goods for own consumption 04, voluntary/trainee/other unpaid 05–12);
13–18 = for payment (self-employment goods/services 13/14, regular wage goods/services
15/16, casual labour goods/services 17/18).

## Usual principal activity status

11 own-account worker · 12 employer · 21 unpaid family helper · 31 regular salaried/wage ·
41 casual (public works) · 51 casual (other) · 81 seeking/available · 91 education ·
92 domestic duties only · 93 domestic duties + free collection/household production ·
94 rentiers/pensioners · 95 unable (disability) · 97 others.

## Diary flags (1 = yes, 2 = no)

`Multiple_Activity_Flag` (33.4% of rows = 1), `Simultaneous_Activity_Flag` (43.2% of
multiple-activity rows = 1), `Major_Activity_Flag` (82.5% = 1).

## Duration-allocation rule (published, verbatim from Statements 6.1/7.1)

Minutes per day "irrespective of whether it is a major activity or not (considering all
the activities in a time slot)": a slot's full duration is credited to **each** activity
reported in it, so simultaneous activities each receive the full slot minutes (which is
why per-participant minutes across the 9 divisions exceed 1,440).
