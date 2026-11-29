---
name: Anti Overengineering
purpose: code-rules
when: Prevent AI over-engineering by keeping changes scoped, simple, and directly tied to the user's request"
source: C:/SLOPGITREPOS_andOtherpeoplesFormats/PatrickJS_awesome-cursorrules/rules/anti-overengineering.mdc
---
---
description: "Prevent AI over-engineering by keeping changes scoped, simple, and directly tied to the user's request"
globs: ["**/*"]
alwaysApply: false
---
# Anti-Over-Engineering

Only change what was asked. Simplest solution first. When unsure, ask.

Do not modify unrequested code, add abstractions without a concrete need, import unnecessary dependencies, rewrite entire files for small changes, or add error handling for impossible scenarios.

Before delivery: verify you only changed requested code, check for simpler approaches, confirm no unrequested files were touched.
