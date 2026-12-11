# How we work on Manuela

Three ideas:

1. **One folder, no copies.** There is one `manuela` folder. Git remembers every version, so there are no `v2`, `v3`, `last` or `final` folders.
2. **Tests stay apart.** `tests/` holds small sketches that try one part. `firmware/` holds the real program. An experiment lives on its own branch until it works.
3. **Memory lives in git.** What Claude knows about Manuela is in `CLAUDE.md`, `.claude/rules/` and `docs/decisions.md`. You see every change as a diff and decide whether to commit it.

---

## 1. One-time setup (Ubuntu)

### Two accounts, two separate sign-ins
| What | Whose account | Where you sign in |
|---|---|---|
| Git and GitHub (commits, the online repo) | **Mariam's** | `git config` in the repo + GitHub sign-in when you publish |
| Claude Code (the Claude panel in VS Code) | **Onik's** Claude subscription | The Claude panel's sign-in screen |

They don't touch each other. Claude runs git on this laptop, so every commit carries Mariam's name and is pushed with Mariam's GitHub login.
Claude's memory for Manuela is in the repo files (`CLAUDE.md` etc.), not in the Claude account, so any Claude account that opens this folder gets the same memory.

### Steps
1. Install git: `sudo apt install git`
2. Install VS Code: download the `.deb` from code.visualstudio.com, then `sudo apt install ./code_*.deb`.
3. Install the Claude Code extension: in VS Code open Extensions (`Ctrl+Shift+X`), search **Claude Code** (publisher Anthropic), click Install. It needs VS Code 1.94 or later and a paid Claude plan.
4. Open any file, click the orange starburst icon at the top right of the editor, choose **Claude.ai subscription**, and sign in with **Onik's** Claude account.
5. Keep using Arduino IDE 2 to upload to the boards. Optional: ask Claude in VS Code to install `arduino-cli`, so it can compile your sketches and find errors by itself.

## 2. Create the repository (once)

```bash
cd ~/Documents
unzip ~/Downloads/manuela-repo-starter.zip     # creates ~/Documents/manuela
cd manuela
git init -b main
git config user.name "Mariam Daghbashyan"
git config user.email "<the email on Mariam's GitHub account>"
```

These two `git config` lines have no `--global`, so Mariam's name is used only in this repo, even if other people use the laptop. Use the same email as Mariam's GitHub account so commits link to her profile.

Copy **only the newest version** of each board into its folder (the contents of the KiCad project folder):

```bash
cp -r ~/Documents/Robot-Manuella/<newest main board folder>/* hardware/main-board/
cp -r ~/Documents/Robot-Manuella/<newest line board folder>/* hardware/line-board/
cp -r ~/Documents/Robot-Manuella/<newest head board folder>/* hardware/head-board/
```

First commit, and a tag that marks the starting point:

```bash
git add .
git commit -m "start: Manuela repo with current boards"
git tag start
```

Keep the old `Robot-Manuella` folder as a backup until you are sure everything is in the repo. After that, archive it and don't work in it anymore.

**Put it online (private):** open the `manuela` folder in VS Code → Source Control (`Ctrl+Shift+G`) → **Publish Branch** → sign in to GitHub as **Mariam** → choose **private** repository. The repo is now at `github.com/<Mariam's username>/manuela` and backed up.

**Optional: let Claude on claude.ai open the same repo.** Claude in VS Code doesn't need this; it works on the files on the laptop. Only for working on the repo from the claude.ai website with Onik's account:
1. On GitHub, Mariam adds Onik's GitHub account as a collaborator (repo **Settings → Collaborators**).
2. Onik connects GitHub in claude.ai settings.
3. If claude.ai still can't open the private repo, Mariam gives the Claude GitHub App access to the `manuela` repo from her GitHub account, because she owns it.

## 3. The daily loop

1. **Open** the `manuela` folder in VS Code. Bottom-left shows the branch. Source Control should show no changes.
2. **Start a task on a new branch.** Click the branch name bottom-left → *Create new branch…* → for example `test/rc522-read`. Or tell Claude: "create branch test/rc522-read".
3. **Start a new Claude conversation for this task.** One task = one branch = one conversation. This stops tasks from mixing.
4. **Work with Claude.** For a big change, use Plan mode first: Claude writes the plan, you approve it, then it edits.
5. **Try it on the robot.**
6. **Commit.** Source Control → click each file to see the diff → write the message → Commit. Small commits are good; many per day is normal.
7. **Finish the branch.**
   - It works → switch to `main`, then Command Palette (`Ctrl+Shift+P`) → *Git: Merge Branch…* → choose your branch. If it is a milestone, add a tag.
   - It doesn't work → switch back to `main`. `main` never gets broken code. Keep the branch as a record, or delete it.
8. **Decision made?** Ask Claude: "add this decision to docs/decisions.md". Commit it with the work.
9. **End of the day:** Sync / Push, so everything is backed up.

### Branch names
| Start with | Use for | Example |
|---|---|---|
| `test/` | trying one part | `test/rc522-read` |
| `feature/` | new behaviour | `feature/qr-greeting` |
| `fix/` | repairing something | `fix/line-thresholds` |
| `board/` | PCB changes | `board/main-gnd-vias` |

### Commit messages: `area: what changed`
- `main-board: add GND vias near Q8`
- `line-board: move J2 to the edge`
- `firmware/main: spin in place at line end`
- `tests: RC522 read test works`
- `memory: add head board decision`

### Tags = versions you want to find again
- `main-board-milled-1`, `line-follow-ok`, `neil-demo`
- Create with `git tag line-follow-ok`, send online with `git push --tags`.
- Ask Claude: "what changed in hardware/main-board since main-board-milled-1?" KiCad files are text, so Claude can compare them.

## 4. Tests vs firmware

- `tests/test_rc522/test_rc522.ino` tries only the RC522.
- When it works: commit it on its branch and merge it.
- Then copy only the working piece into `firmware/main_esp32c6/`, in its own commit: `firmware/main: add RC522 reading (from tests/test_rc522)`.
- Tests stay in the repo. They are useful later when hardware misbehaves.

## 5. Memory: where Claude's knowledge lives

| File | What it holds | Who writes it | In git? |
|---|---|---|---|
| `CLAUDE.md` | Main facts and working rules. Claude reads it at the start of every conversation. | You, or Claude when you say "add this to CLAUDE.md" | Yes |
| `.claude/rules/pcb.md` | PCB rules. Loads only when Claude works in `hardware/`. | Same | Yes |
| `.claude/rules/firmware.md` | Code rules. Loads only in `firmware/` and `tests/`. | Same | Yes |
| `docs/decisions.md` | Dated history of decisions | Claude adds a line, you review | Yes |
| `.claude/settings.json` | Auto memory off. Claude must ask before editing anything in `hardware/` and before `git push`. | You | Yes |
| `CLAUDE.local.md` | Your personal notes, not shared | You | No (ignored) |

- **Auto memory is off** for this project, so Claude saves nothing outside the repo. (When it is on, Claude saves notes in `~/.claude/projects/…`, outside git.)
- **To change memory:** tell Claude "add to CLAUDE.md: …" → check the diff → commit with `memory: …`.
- **To see what Claude knows:** open `CLAUDE.md`, or type `/memory` in the Claude panel.
- **A wrong memory:** edit the line and commit. Git keeps the old version if you need it.
- Keep `CLAUDE.md` short (under ~200 lines). Put details in the rules files or `docs/decisions.md`.

## 6. Claude Code in VS Code: useful things

- **Open:** orange starburst icon, top right of the editor.
- **Point at files:** type `@` and the file name. Selected text is sent with your message.
- **Permission modes:** new conversations start in auto mode (Claude edits without asking). Files in `hardware/` still ask, because of `.claude/settings.json`. Switch to Manual mode if you want to approve every edit.
- **Plan mode:** Claude plans first, you approve, then it edits.
- **Checkpoints / rewind:** undo Claude's edits inside one conversation. Git is the permanent history.
- **Several conversations:** keep one per task; don't continue an old conversation for a new task.

## 7. What never goes into git

- WiFi passwords and API keys → `secrets.h` next to the `.ino` (ignored). Commit `secrets.example.h` with empty values.
- Build output, KiCad backups and lock files (already in `.gitignore`).
- Videos and very large photos. Compress photos (as in Fab Academy) into `docs/images/`; link videos instead.

## 8. Git cheat sheet

```bash
git status               # what changed, which branch am I on
git log --oneline        # history
git switch main          # go to main
git switch -c test/x     # create a new branch and go to it
git diff                 # see changes not committed yet
git tag line-follow-ok   # mark this version
git push --tags          # send tags online
git restore <file>       # throw away changes in a file (careful)
```
