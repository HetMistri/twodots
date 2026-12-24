# Graph Report - twodots  (2026-12-14)

## Corpus Check
- Corpus is ~3,338 words - fits in a single context window. You may not need a graph.

## Summary
- 133 nodes · 130 edges · 21 communities (9 shown, 12 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 1% AMBIGUOUS · INFERRED: 2 edges (avg confidence: 0.8)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Client Package Dependencies
- App TypeScript Config
- Node TypeScript Config
- React App Entry & Assets
- Django ASGI/WSGI Entry
- Vite Template & Tooling
- Oxlint Configuration
- NPM Scripts
- Logo & Hero Assets
- HTML Entry Point
- TSConfig Project References
- Bluesky Icon
- Discord Icon
- Documentation Icon
- GitHub Icon
- Icon Sprite Sheet
- Social Profile Icon
- X Icon

## God Nodes (most connected - your core abstractions)
1. `compilerOptions` - 18 edges
2. `compilerOptions` - 15 edges
3. `scripts` - 5 edges
4. `react` - 4 edges
5. `React + TypeScript + Vite Template` - 4 edges
6. `rules` - 3 edges
7. `react-dom` - 3 edges
8. `@vitejs/plugin-react` - 3 edges
9. `vite` - 3 edges
10. `Vite Logo` - 3 edges

## Surprising Connections (you probably didn't know these)
- `Favicon Lightning Mark` --semantically_similar_to--> `Vite Logo`  [INFERRED] [semantically similar]
  client/public/favicon.svg → client/src/assets/vite.svg
- `Hero Image Asset` --conceptually_related_to--> `Vite Logo`  [AMBIGUOUS]
  client/src/assets/hero.png → client/src/assets/vite.svg
- `React Logo` --conceptually_related_to--> `Vite Logo`  [INFERRED]
  client/src/assets/react.svg → client/src/assets/vite.svg

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Icon Sprite Sheet Symbols** — client_public_icons_icon_sprite_sheet, client_public_icons_bluesky_icon, client_public_icons_discord_icon, client_public_icons_documentation_icon, client_public_icons_github_icon, client_public_icons_social_icon, client_public_icons_x_icon [EXTRACTED 1.00]

## Communities (21 total, 12 thin omitted)

### Community 0 - "Client Package Dependencies"
Cohesion: 0.11
Nodes (25): devDependencies, oxlint@^1.94.0, @types/node@^26.6.6, @types/react@^19.3.0, @types/react-dom@^19.3.0, typescript@~7.0.2, vite@^8.4.0, @vitejs/devtools@^0.8.3 (+17 more)

### Community 1 - "App TypeScript Config"
Cohesion: 0.10
Nodes (19): compilerOptions, allowArbitraryExtensions, allowImportingTsExtensions, erasableSyntaxOnly, jsx, lib, module, moduleDetection (+11 more)

### Community 2 - "Node TypeScript Config"
Cohesion: 0.12
Nodes (16): compilerOptions, allowImportingTsExtensions, erasableSyntaxOnly, lib, module, moduleDetection, noEmit, noFallthroughCasesInSwitch (+8 more)

### Community 3 - "React App Entry & Assets"
Cohesion: 0.19
Nodes (6): dependencies, react@^19.3.1, react-dom@^19.3.1, App(), react, react-dom

### Community 5 - "Vite Template & Tooling"
Cohesion: 0.25
Nodes (8): Oxc, Oxlint Configuration, React Compiler, React + TypeScript + Vite Template, SWC, Type-Aware Lint Rules, @vitejs/plugin-react, @vitejs/plugin-react-swc

### Community 6 - "Oxlint Configuration"
Cohesion: 0.33
Nodes (5): plugins, rules, react/only-export-components, react/rules-of-hooks, $schema

### Community 7 - "NPM Scripts"
Cohesion: 0.40
Nodes (5): scripts, build, dev, lint, preview

### Community 8 - "Logo & Hero Assets"
Cohesion: 0.50
Nodes (4): Favicon Lightning Mark, Hero Image Asset, React Logo, Vite Logo

### Community 10 - "HTML Entry Point"
Cohesion: 0.67
Nodes (3): Client HTML Entry Point, Main Module Entry (/src/main.tsx), Root Mount Point (#root)

## Ambiguous Edges - Review These
- `Hero Image Asset` → `Vite Logo`  [AMBIGUOUS]
  client/src/assets/hero.png · relation: conceptually_related_to

## Knowledge Gaps
- **16 isolated node(s):** `React Compiler`, `Type-Aware Lint Rules`, `Oxc`, `SWC`, `Root Mount Point (#root)` (+11 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 81 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **12 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `react` connect `React App Entry & Assets` to `Client Package Dependencies`?**
  _High betweenness centrality (0.028) - this node is a cross-community bridge._
- **What connects `React Compiler`, `Type-Aware Lint Rules`, `Oxc` to the rest of the system?**
  _16 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Client Package Dependencies` be split into smaller, more focused modules?**
  _Cohesion score 0.10541310541310542 - nodes in this community are weakly interconnected._
- **Should `App TypeScript Config` be split into smaller, more focused modules?**
  _Cohesion score 0.1 - nodes in this community are weakly interconnected._
- **Should `Node TypeScript Config` be split into smaller, more focused modules?**
  _Cohesion score 0.11764705882352941 - nodes in this community are weakly interconnected._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `Hero Image Asset` and `Vite Logo`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._