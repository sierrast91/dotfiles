# Moving from the old layout to the new one

The old setup stowed the whole `.config` folder. Do these steps **in order** on your
computer. Nothing here deletes your data.

## 0. Check which situation you're in

```sh
ls -ld ~/.config
```

- `~/.config -> dotfiles/.config` (a symlink): **all your app data lives inside
  `~/dotfiles/.config`**. Follow every step below, including step 3.
- A normal directory: skip step 3.

## 1. Save your current config to `main` (commit, not stash)

Only add the config files you actually changed. **Never `git add -A`**: that would
pick up the Electron/VS Code caches again.

```sh
cd ~/dotfiles
git checkout main
git status                       # see what changed
git add .config/hypr .config/waybar .config/wofi .config/alacritty \
        .config/tmux .config/zshell/.zshrc .config/zshell/.p10k.zsh \
        .config/lazygit .zprofile .gitconfig
# (if git says a path "did not match", just leave that one out)
git commit -m "Snapshot of live config before migration"
git push origin main
```

`.config/nvim` is its own repo. Push it separately (`cd ~/.config/nvim && git push`).

## 2. Get the new layout

If the branch made it to GitHub:

```sh
git fetch origin claude/adoring-mccarthy-3gyyb5
git branch new-layout origin/claude/adoring-mccarthy-3gyyb5
```

Otherwise, from the `dotfiles.bundle` file Claude sent you:

```sh
git fetch ~/Downloads/dotfiles.bundle claude/adoring-mccarthy-3gyyb5:new-layout
```

## 3. Only if `~/.config` was a symlink: give it back its own folder

This turns `~/.config` back into a real directory with all your app data, so the repo no
longer holds it. Run it from a TTY (Ctrl+Alt+F2), not inside Hyprland.

```sh
rm ~/.config                          # removes ONLY the symlink, not the data
cp -a ~/dotfiles/.config ~/.config    # app data back where it belongs
ls ~/.config                          # check that everything is there
```

## 4. Switch the repo to the new layout and link it

```sh
cd ~/dotfiles
git checkout new-layout
./install.sh --link
```

`install.sh` moves every real file it would replace (old `hyprland.conf`, old
`.zprofile`, …) into `~/.dotfiles-backup/<timestamp>/`. Nothing is overwritten.

## 5. Bring over anything you changed since 14 June 2026

Most files were rewritten (Hyprland is now Lua), so a `git merge` would conflict on
almost everything. Instead, look at what you changed in step 1 and copy it over by hand:

```sh
git diff 203b123 main --stat          # which files you changed since then
git diff 203b123 main -- .config/hypr # what exactly changed
```

The Hyprland settings go in `hypr/.config/hypr/hyprland.lua`. Or push `main` and ask
Claude to port them for you.

## 6. Finish

```sh
git push -u origin new-layout          # then merge it into main on GitHub
git rm -r --cached .config && rm -rf ~/dotfiles/.config   # old cache copy, step 3 already copied it
git commit -m "Remove old .config copy" && git push
```

Only run the `rm -rf` after step 3 has succeeded (or if `~/.config` was never a symlink),
and after checking that `~/.config` has your data.
