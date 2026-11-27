# RuralFreight — Design System

## 1. Visual Direction

RuralFreight blends the calm precision of Linear and Stripe with logistics-specific operational clarity inspired by Fleetora (fleet cards, capacity utilization) and Routerra (ordered multi-stop rails and map-first route workspaces).

## 2. Color Tokens (`src/styles/globals.css` `@theme`)

| Token | Hex | Usage |
| :--- | :--- | :--- |
| `--color-navy` | `#17324D` | Primary brand navy, sidebar surface, primary buttons |
| `--color-blue` | `#2878C8` | Active navigation highlight, secondary actions, info accents |
| `--color-teal` | `#13A89E` | Brand mark accent, pooling/route highlights |
| `--color-canvas` | `#F7F9FC` | Application background canvas |
| `--color-surface` | `#FFFFFF` | Cards, topbar, dropdowns |
| `--color-ink-primary` | `#172B3A` | Headings, primary data values |
| `--color-ink-secondary` | `#64748B` | Labels, helper text, table metadata |
| `--color-border-subtle` | `#E5EAF0` | 1px card borders, dividers |
| `--color-success` | `#16A34A` | Approved, delivered, optimal fit |
| `--color-warning` | `#F59E0B` | Pending approval, dev-only mock indicators |
| `--color-error` | `#DC2626` | Cancelled, validation errors, sign-out |

## 3. Typography & Layout Standards

- **Font Family:** `Inter` (`--font-sans`), with `tabular-nums` on weights, distances, capacities, and INR currency amounts.
- **Elevation:** Crisp `1px` `#E5EAF0` borders and minimal shadows (`0 1px 2px rgba(23,43,58,0.04)`). No neon colors, excessive gradients, or decorative glassmorphism.
- **Responsive Shell:** Fixed `256px` collapsible sidebar on `lg+` viewports (`68px` collapsed), switching to an accessible Radix `Sheet` drawer on mobile/tablet viewports.
