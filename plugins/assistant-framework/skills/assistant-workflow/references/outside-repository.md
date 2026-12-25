# Outside a repository

Load this before the first edit when the thing to change belongs to no
repository: a script, scheduled task, automation, setting, hook, piece of
infrastructure, agent instruction, or anything else that runs or controls how
something runs. It also covers a one-time operation that changes or deletes many
files or records. A setting counts at any size, and so does
removing or uninstalling something that runs. The ordinary path and its size
rules stay the same; this file says what differs.

- Files tracked in a repository, the current one included, follow the ordinary path:
  Git is the way back for committed content (save uncommitted changes first), and
  the review and delivery sections below do not apply. A bulk operation there uses
  only the last paragraph of "Way back".
- For a standalone skill, assistant-skill-creator owns the content; the rules
  below still apply.

## Way back

Before changing, replacing or removing an existing file, task, setting or program:

1. Save a copy without its secret values in a place that lasts, not the
   session's scratch folder. Never write a secret into the copy first and remove
   it later. For a task, include its schedule, settings and whether it was on.
2. Name each secret left out and where its value still lives.
3. Read the copy back and confirm it is complete, apart from those secrets.

If a secret's value exists only in the original, keep the original in place,
switched off. When there is no way back, ask before replacing or deleting.

Before stopping or removing anything, find what still uses or starts it, such as a hook
entry, a schedule or another program. Remove or change that reference in the same change, or
ask when something still needs it.

For a program, the way back is how to install it again plus a copy of the settings
and data that its removal deletes. Stop it before copying its data. When
that data is large or can be downloaded again, list it and ask what to keep.

For an edit in place, the undo reverses only the changed lines or fields. Never
restore a copy with secrets removed over a file that holds them, and mark such a
copy as incomplete.

For a one-time operation, first list what it will touch, try it on a few copies,
and keep a record that can reverse it, such as old and new names.

## Review before it is live

There is no merge to hold the change back, so build and test it switched off. The
independent review passes before it is switched on or replaces the live one. The
reviewer compares it with the saved copy instead of a Git diff; its snapshot
identity is a `content_digest`. When a change can only be made live, review the
exact proposed change first. After switching on, only confirm the live state.

Until the review has passed, test anything that deletes, overwrites or sends with
a dry run, on copies or against a harmless target, never on the real data or
recipients.

## Moving or replacing something that runs on a schedule

A short gap is better than a double run. If a missed run would be worse, ask which
one to accept before step 4. In order:

1. Test the new one with its schedule off, where the schedule will run it.
2. Pass the review above.
3. Choose a moment away from a due run.
4. Switch the old one off, confirm it is off and that no run is in progress, and
   keep it.
5. Switch the new one on and confirm its next run time, time zone included.
6. Name any run that was missed.
7. Check the first scheduled run, or name that check as owed and who does it.
8. Delete the old one later, with approval.

If step 5 or the first scheduled run fails, switch the new one off, confirm it is
off, then put the old one back on.

## Access, production and other people

The [AI usage policy](ai-usage-policy.md) does not allow the agent to change access
controls or permissions, a firewall rule included. Prepare the exact change and its
undo, and hand it to the user to perform. Do the same with a change that reaches
production or that other people receive or depend on: the same policy treats it as a
deployment.

## Delivery

There is no branch, commit or pull request. Do not create a repository to hold the
work unless the user agrees. The handoff names every changed path, task and
setting, where the way back is, and how to undo the change.
