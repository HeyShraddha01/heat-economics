# Dashboard layout and state coverage audit

Captured 2026-11-24 with headless Chromium from the current local frontend at http://127.0.0.1:3000. Routes were checked at desktop (1440px), tablet (900px), and phone (390px), in light and dark themes.

- 33 state profiles were selected on each of 3 routes at each of 3 viewport sizes and 2 themes (594 state-route checks).
- Checks: page horizontal overflow, state-selector synchronization, visible text clipping in headings, labels, controls and state names.
- Layout findings: 0.
- Provenance dialog captures: 6; footer remained within dialog: true.
- The overview, state-profile and heat-and-grid routes plus the data-provenance dialog are captured. Boundary source, coverage and validation limits are described in the app's source details.

## State coverage

Jharkhand, Rajasthan, Bihar, Uttar Pradesh, Madhya Pradesh, Gujarat, Andhra Pradesh, Assam, Nagaland, Chhattisgarh, Maharashtra, Haryana, Mizoram, Odisha, Karnataka, Telangana, Tamil Nadu, Uttarakhand, Meghalaya, West Bengal, The Dadra And Nagar Haveli And Daman And Diu, Kerala, Punjab, Goa, Lakshadweep, Manipur, Himachal Pradesh, Delhi, Puducherry, Chandigarh, Sikkim, Arunachal Pradesh, Tripura

## Findings

No horizontal page overflow, state-selection mismatch, or clipped visible text was found in the automated scan.
