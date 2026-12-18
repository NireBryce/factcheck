---
name: git-archaeology
description: Finds the commit that added, changed or removed something when the file has since been renamed or moved.
when_to_use: Asked when something was removed, git log on a file's current path comes back empty, or about to conclude no commit ever touched something.
---

# Finding a change in git history despite renames

## Applies to

You need the commit behind a date or claim you are about to record, or
you are asked when a check, config key or comment was removed, and
`git log` limited to the file's current path returned nothing. Use it
also before concluding that no commit ever touched something: an empty
result usually means the path filter was wrong, not that the history is
empty.

## The problem

`git log -- <path>`, and the pickaxe options `-S` and `-G` combined with
a path, only match commits in which *that exact path* changed. If the
file was moved or renamed, commits made under its old path don't match.
factcheck itself was extracted from a checker that lived at different
paths in another repository, so much of its history is not in this
repository at all. For anything older than the extraction, look in
nixos-configs.

## Steps

1. **Choose a search string that existed word for word** where you
   expect the change, such as the exact text of the removed line. A
   distinctive phrase works better than a common word.
2. **Search across all paths the file has had:**

   ```sh
   git log --all --format='%h %cs %s' -S '<needle>' -- '*<filename>'
   ```

   In a pathspec that is only a wildcard, `*` also matches directory
   separators, so `'*links.py'` matches every path the file has had.
   (The `:(glob)` form makes `*` stop at one directory level, which is
   the opposite of what you want here, so don't start with it.) With a
   distinctive enough search string, you can leave out the pathspec
   entirely.
3. **Read the dates from `%cs` instead of narrowing with `--since` or
   `--until`.** Filtering the results by date afterwards is safe; what
   produces a wrongly empty result is narrowing the search with a wrong
   path. `%cs` is the committer date, which is when the commit landed.
4. **Check the result.** A pickaxe match means the number of occurrences
   of the string changed in that commit, which a move also does, so it
   is not necessarily the commit you want. Read it with
   `git show <hash> -- '*<filename>'`.
5. **Record the hash together with the date**, not a date plus a note
   about how sure you are. The hash keeps the claim checkable after the
   next rename.

## If something fails

- The search still returns nothing: the string never existed word for
  word. Go back to step 1 and choose a different line.
- Several matches, and none of them removes the line: the matching
  commits moved it. Go back to step 4 and read each one.

## See also

`fact-hygiene`, which covers where those hashes get recorded. Adapted
from nixos-configs' `git-archaeology` skill.
