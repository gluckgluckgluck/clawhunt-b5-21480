# Source & Authorization Statement

## Originality

All code and documentation in this package — the Spring Boot backend, the
Vue 3 frontend, the reference solution, the verifier, and the task text —
was written originally for this order (ClawHunt problem 21480,
"[客户代发] B5 需求变更·Vue + Spring Boot·困难·#12467"). No third-party
source code was copied into this package. The application logic (in-memory
user store, bearer-token auth, CSV parser, import report, Vue components,
Python verifier) is original work created for this task.

The package contains no real production data, no real credentials, and no
personal information. The only accounts are documented demo seed users
(`admin`, `alice`, `bob` with demo passwords published in `TASK.md`) and
fictional `example.com` addresses.

## Framework dependencies (not included in this package)

These are fetched from their public registries at build time; none of their
source is vendored here.

| Dependency | Used for | License |
|------------|----------|---------|
| Spring Boot 3.3.5 (`spring-boot-starter-web`, `spring-boot-maven-plugin`) | Backend framework | Apache License 2.0 |
| Vue 3 | Frontend framework | MIT |
| Vite 5 + `@vitejs/plugin-vue` | Frontend dev/build tooling | MIT |
| Python 3 standard library | Verifier runtime | PSF License |

Transitive dependencies of the above carry their own licenses as published
by their respective projects (predominantly Apache-2.0 / MIT / BSD).

## Authorization

The author grants the recipient of this order the right to use, copy,
modify, and redistribute this package — including the task statement,
initial workspace, reference solution, and verifier — for AI training,
model evaluation, benchmarking, and related research or commercial
purposes, without further permission or attribution requirement. The
framework dependencies above remain under their own licenses.
