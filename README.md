# Una by Example

Small, complete Una programs, one per page of the Learn section of the Una website. Each directory below a chapter is a package you can check and run as it is:

```sh
cd 01-hello/day-to-day
una check .
una run .
```

Every example is checked against the una release that `una.lock` names. `expected/` holds what that release prints or reports for it. Each `try/N` holds a change suggested on the page, with its own expected outcome.

## Layout

- `NN-chapter/README.md`: the chapter's page.
- `NN-chapter/MM-page/`: a page. It holds `README.md` (the page's text), `una.toml`, `verification.lock` and `src/`, the package. It also holds `expected/` and `try/`, which the checks use and `una` never reads.

A package of edition `0.4` holds `ita.una` and `ita.lock` instead of `una.toml` and `verification.lock`, and its path dependencies, if any, under `deps/<name>/`, each a package with its own `ita.una` and `src/`. A package has exactly one manifest: `una.toml` or `ita.una`, never both.

A chapter whose `README.md` says `template: 2` in its front matter is a single long page instead, with its packages under `steps/`, `day-to-day/`, `mistakes/` and `exercises/`, and every block on the page included from them. `TEMPLATE.md` describes it: the parts, the includes, the components, the style guide and the review checklist. The other chapters keep the layout above until they are rewritten.

`patterns/` is a second collection beside the chapters: entries that each take one known problem, a data structure, an algorithm or a design pattern, and show the form its solution takes in Una. An entry is `patterns/<group>/<slug>/`, with its page, the package `program/` and the changes `una check` refuses under `refused/`. `PATTERNS.md` describes it.

## Checking

```sh
python3 -B scripts/check.py --una "$(command -v una)"
```

On every page and translation, English or translated, template 1 or 2, the check also refuses what the website would render as code that no package backs: a `$$` line, indented code, a fence inside a quote or a list, and invisible or control characters.

This needs Python 3 and the `una` of `una.lock`, which has Z3 built in. The expected outputs of `una report .` are those of macOS on Apple silicon (`aarch64-apple-darwin`), since a report names the host it ran on; from una 0.5.7 that is the one platform a release ships for, so the check runs there only. `python3 -B scripts/check.py --self-test` checks the script itself and needs neither; `python3 -B scripts/test_template2.py` runs only the tests of the template 2 rules, and `python3 -B scripts/test_patterns.py` those of `patterns/`. `python3 -B scripts/check.py --fill` writes the included text into the blocks of the template 2 pages and of the entries of `patterns/`, and needs no `una`.

## Translations

Pages may be translated, into Brazilian Portuguese (`pt-br`) or Spanish (`es`), under `translations/<locale>/`, at the path of the English page: `translations/pt-br/01-hello/README.md` translates `01-hello/README.md`. A translated page points to the same package: the code is never copied. When a chapter moves to template 2, its template 1 translations are removed, and a new translation starts from the new page. The downloads stay in English.

A translation's front matter keeps the English page's `learn`, `editions` and `codes`, translates its `title`, and adds two fields:

- `source`: the SHA-256 of the English README it translates (`shasum -a 256 01-hello/README.md`).
- `status`: `draft`, or `approved` once a fluent speaker of the language has reviewed it.

`scripts/check.py` checks each translation against its English page:

- The same headings, with as many numbered items under each.
- The same code and links: every inline code span, every fenced block, every link target, reference definition and URL of the English page, no more and no fewer, and no HTML tag it does not have. Code stays in English, the comments inside fenced blocks included, and so do commands, identifiers, diagnostic codes and what a program prints. Only the prose around them is translated.
- An `approved` translation whose `source` is not the digest of the current English page fails the check: the English page changed after the review. Set it back to `draft` with the change, or review it again. A `draft` one is reported as out of date.

The website shows a translated page only when it is `approved` and its `source` matches; otherwise it shows the English page. A draft never appears on the website. The terms follow the glossaries of the website, one per language.

## Downloads

Each release of this repository is named after the una release it is checked against, such as `for-una-0.3.14`. A later release checked against the same una release adds a sequence number, starting at 2: `for-una-0.3.15-2`, then `for-una-0.3.15-3`. Published releases are never replaced. It carries one archive per page of a template 1 chapter (`01-01-package.tar.gz`), one archive per template 2 chapter (`07-failure.tar.gz`, its page and every package, each overlay resolved into a whole package that runs as it is), one archive of everything, and `SHA256SUMS`, all built by `python3 -B scripts/archive.py OUT`. `archive.py` refuses a symbolic link anywhere in a chapter, and the check compares every archived package, byte for byte, with the copy of it that the check runs.

A release is published once and never changes: its name, its archives and the commit they were built from stay as they are. The next release takes a new name, such as `for-una-0.3.15` for the next una release, or `for-una-0.3.14-2` for new archives checked against the same one, and it is built from exactly the commit that the website's Learn pin names. `for-una-0.3.14` stays untouched. `-B` keeps Python from writing bytecode into the repository, which `check.py` refuses.

## License

Apache-2.0. See `LICENSE`.
