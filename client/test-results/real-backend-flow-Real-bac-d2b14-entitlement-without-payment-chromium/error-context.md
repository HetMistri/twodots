# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: real-backend-flow.spec.ts >> Real backend flow (frontend -> backend -> frontend, no API mocking) >> Employer purchase journey: register -> login -> search -> preview -> cart -> checkout -> no entitlement without payment
- Location: tests/e2e/real-backend-flow.spec.ts:95:3

# Error details

```
Test timeout of 30000ms exceeded.
```

```
Error: locator.click: Test timeout of 30000ms exceeded.
Call log:
  - waiting for locator('article h3').first()

```

# Page snapshot

```yaml
- generic [ref=f1e3]:
  - complementary "Employer navigation" [ref=f1e4]:
    - generic [ref=f1e5]:
      - generic [aria-hidden] [ref=f1e6]: "2"
      - generic [ref=f1e7]:
        - text: 2·Twodots
        - generic [ref=f1e8]: Employer
    - generic [ref=f1e9]: Employer
    - navigation "Primary" [ref=f1e10]:
      - generic [ref=f1e11]:
        - link "Dashboard" [ref=f1e12] [cursor=pointer]:
          - /url: /employer
        - link "Search Candidates" [ref=f1e16] [cursor=pointer]:
          - /url: ""
        - link "Cart" [ref=f1e20] [cursor=pointer]:
          - /url: /employer/cart
        - link "Purchases" [ref=f1e26] [cursor=pointer]:
          - /url: /employer/purchases
        - link "Orders" [ref=f1e30] [cursor=pointer]:
          - /url: /employer/orders
        - link "Downloads" [ref=f1e34] [cursor=pointer]:
          - /url: /employer/downloads
        - link "Company" [ref=f1e38] [cursor=pointer]:
          - /url: /employer/company
        - link "Support" [ref=f1e44] [cursor=pointer]:
          - /url: /employer/support
        - link "Settings" [ref=f1e52] [cursor=pointer]:
          - /url: /employer/settings
    - button "Log out" [ref=f1e57] [cursor=pointer]
  - generic [ref=f1e61]:
    - banner [ref=f1e62]:
      - generic [ref=f1e63]: Search Candidates
      - generic [aria-hidden] [ref=f1e64]: EE
    - main [ref=f1e65]:
      - navigation "Breadcrumb" [ref=f1e66]:
        - link "Employer" [ref=f1e68] [cursor=pointer]:
          - /url: /employer
        - generic [ref=f1e69]: / Search Candidates
      - generic [ref=f1e70]:
        - generic [ref=f1e71]:
          - generic [ref=f1e72]:
            - heading "Search candidates" [level=1] [ref=f1e73]
            - paragraph [ref=f1e74]: Find employee-confirmed profiles using the categories and filters that matter to you.
          - link "View cart" [ref=f1e75] [cursor=pointer]:
            - /url: /employer/cart
        - generic [ref=f1e76]:
          - generic [ref=f1e77]: Search candidates
          - searchbox "Search candidates" [ref=f1e82]
        - generic [ref=f1e83]:
          - complementary "Candidate filters" [ref=f1e84]:
            - group "Filters" [ref=f1e85]:
              - text: Category
              - combobox "Category" [ref=f1e87] [cursor=pointer]:
                - option "Any category" [selected]
                - option "Data Science"
                - option "Design"
                - option "Engineering"
              - text: Subcategory
              - combobox "Subcategory" [ref=f1e88] [cursor=pointer]:
                - option "Any subcategory" [selected]
                - option "ML"
                - option "UI/UX"
                - option "Backend"
                - option "Frontend"
              - text: City
              - textbox "City" [ref=f1e89]:
                - /placeholder: e.g. Ahmedabad
              - text: Experience months
              - spinbutton "Experience months" [ref=f1e90]
              - paragraph [ref=f1e91]: Exact months filter.
          - region "Candidate results" [ref=f1e92]:
            - generic [ref=f1e93]:
              - paragraph [ref=f1e94]: 4 candidates found
              - 'button "Toggle view: grid" [ref=f1e96] [cursor=pointer]'
            - generic [ref=f1e97]:
              - generic [ref=f1e98]:
                - article [ref=f1e99]:
                  - generic [ref=f1e100]:
                    - generic [aria-hidden] [ref=f1e101]: C6
                    - generic [ref=f1e102]:
                      - heading "Candidate 6" [level=4] [ref=f1e103]
                      - paragraph [ref=f1e104]: Backend Engineer
                      - paragraph [ref=f1e105]: Ahmedabad · 4 yrs experience
                    - generic [ref=f1e106]: Engineering
                  - generic [ref=f1e107]:
                    - generic [ref=f1e108]: Django
                    - generic [ref=f1e109]: Python
                    - generic [ref=f1e110]: SQL
                  - generic [ref=f1e111]:
                    - generic [ref=f1e112]: ₹750
                    - link "View preview" [ref=f1e114] [cursor=pointer]:
                      - /url: /employer/candidates/6/preview
                  - paragraph [ref=f1e115]: Contact & CV available after purchase
                - generic [ref=f1e116]:
                  - link "View preview" [ref=f1e117] [cursor=pointer]:
                    - /url: /employer/candidates/6/preview
                  - button "In cart" [disabled]
              - generic [ref=f1e118]:
                - article [ref=f1e119]:
                  - generic [ref=f1e120]:
                    - generic [aria-hidden] [ref=f1e121]: C5
                    - generic [ref=f1e122]:
                      - heading "Candidate 5" [level=4] [ref=f1e123]
                      - paragraph [ref=f1e124]: Machine Learning Engineer
                      - paragraph [ref=f1e125]: Hyderabad · 5.5 yrs experience
                    - generic [ref=f1e126]: Data Science
                  - generic [ref=f1e127]:
                    - generic [ref=f1e128]: Machine Learning
                    - generic [ref=f1e129]: Python
                    - generic [ref=f1e130]: SQL
                  - generic [ref=f1e131]:
                    - generic [ref=f1e132]: ₹9,000
                    - link "View preview" [ref=f1e134] [cursor=pointer]:
                      - /url: /employer/candidates/5/preview
                  - paragraph [ref=f1e135]: Contact & CV available after purchase
                - generic [ref=f1e136]:
                  - link "View preview" [ref=f1e137] [cursor=pointer]:
                    - /url: /employer/candidates/5/preview
                  - button "In cart" [disabled]
              - generic [ref=f1e138]:
                - article [ref=f1e139]:
                  - generic [ref=f1e140]:
                    - generic [aria-hidden] [ref=f1e141]: C4
                    - generic [ref=f1e142]:
                      - heading "Candidate 4" [level=4] [ref=f1e143]
                      - paragraph [ref=f1e144]: Product Designer
                      - paragraph [ref=f1e145]: Pune · 3.5 yrs experience
                    - generic [ref=f1e146]: Design
                  - generic [ref=f1e147]:
                    - generic [ref=f1e148]: Figma
                    - generic [ref=f1e149]: React
                  - generic [ref=f1e150]:
                    - generic [ref=f1e151]: ₹500
                    - link "View preview" [ref=f1e153] [cursor=pointer]:
                      - /url: /employer/candidates/4/preview
                  - paragraph [ref=f1e154]: Contact & CV available after purchase
                - generic [ref=f1e155]:
                  - link "View preview" [ref=f1e156] [cursor=pointer]:
                    - /url: /employer/candidates/4/preview
                  - button "In cart" [disabled]
              - generic [ref=f1e157]:
                - article [ref=f1e158]:
                  - generic [ref=f1e159]:
                    - generic [aria-hidden] [ref=f1e160]: C3
                    - generic [ref=f1e161]:
                      - heading "Candidate 3" [level=4] [ref=f1e162]
                      - paragraph [ref=f1e163]: Frontend Engineer
                      - paragraph [ref=f1e164]: Bengaluru · 4.5 yrs experience
                    - generic [ref=f1e165]: Engineering
                  - generic [ref=f1e166]:
                    - generic [ref=f1e167]: Figma
                    - generic [ref=f1e168]: React
                    - generic [ref=f1e169]: SQL
                  - generic [ref=f1e170]:
                    - generic [ref=f1e171]: ₹750
                    - generic [ref=f1e172]:
                      - link "View preview" [ref=f1e173] [cursor=pointer]:
                        - /url: /employer/candidates/3/preview
                      - button "Add to cart" [ref=f1e174] [cursor=pointer]
                  - paragraph [ref=f1e175]: Contact & CV available after purchase
                - link "View preview" [ref=f1e177] [cursor=pointer]:
                  - /url: /employer/candidates/3/preview
            - navigation "Pagination" [ref=f1e178]:
              - button "Previous" [disabled]
              - generic [ref=f1e179]: Page 1 of 1
              - button "Next" [disabled]
```

# Test source

```ts
  1  | import type { Page, Locator } from '@playwright/test'
  2  | import { BasePage } from './base.po'
  3  | 
  4  | export class SearchPage extends BasePage {
  5  |   readonly urlPath = '/employer/search'
  6  | 
  7  |   readonly searchInput: Locator = this.page.getByPlaceholder('Search candidates')
  8  |   readonly candidateCards: Locator = this.page.locator('article')
  9  |   readonly cardHeadings: Locator = this.page.locator('article h3')
  10 |   readonly addToCartButtons: Locator = this.page.getByRole('button', { name: 'Add to cart' })
  11 |   readonly filterCityInput: Locator = this.page.getByLabel('City')
  12 |   readonly filterCategoryInput: Locator = this.page.getByLabel('Category')
  13 |   readonly toggleViewButton: Locator = this.page.getByRole('button', { name: /Toggle view:/ })
  14 |   readonly emptyText: Locator = this.page.getByText('No candidates', { exact: true })
  15 | 
  16 |   constructor(page: Page) {
  17 |     super(page)
  18 |   }
  19 | 
  20 |   async goto(): Promise<void> {
  21 |     await super.goto(this.urlPath)
  22 |   }
  23 | 
  24 |   async waitForResults(): Promise<void> {
  25 |     await this.searchInput.waitFor({ state: 'visible' })
  26 |   }
  27 | 
  28 |   async cardCount(): Promise<number> {
  29 |     return await this.candidateCards.count()
  30 |   }
  31 | 
  32 |   async nthCardHeading(index: number): Promise<string | null> {
  33 |     return await this.cardHeadings.nth(index).textContent()
  34 |   }
  35 | 
  36 |   async clickCardHeading(index: number): Promise<void> {
> 37 |     await this.cardHeadings.nth(index).click()
     |                                        ^ Error: locator.click: Test timeout of 30000ms exceeded.
  38 |   }
  39 | 
  40 |   async fillSearch(value: string): Promise<void> {
  41 |     await this.searchInput.fill(value)
  42 |   }
  43 | }
  44 | 
```