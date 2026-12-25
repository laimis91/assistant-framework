# Outside a repository

Load this before the first edit when the thing to change belongs to no
repository: a script, scheduled task, automation, setting, hook, piece of
infrastructure, agent instruction, or anything else that runs or controls how
something runs. It also covers a one-time operation that changes or deletes many
files or records. A setting counts at any size. The ordinary path and its size
rules stay the same; this file says what differs.

- A file that belongs to another repository follows that repository.
- A standalone skill follows assistant-skill-creator.

## Way back

Before changing or replacing an existing file, task or setting:

1. Save a copy in a place that lasts, not the session's scratch folder. For a
   task, include its schedule, settings and whether it was on.
2. Leave secret values out. Name each one and where its value still lives.
3. Read the copy back and confirm it is complete, apart from those secrets.

If a secret's value exists only in the original, keep the original in place,
switched off. When there is no way back, ask before replacing or deleting.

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

## Moving or replacing something that runs on a schedule

A short gap is better than a double run, unless a missed run is worse. In order:

1. Test the new one with its schedule off, where the schedule will run it. Use a
   dry run or a harmless target when a run has outside effects.
2. Pass the review above.
3. Choose a moment away from a due run.
4. Switch the old one off, confirm it is off, and keep it.
5. Switch the new one on and confirm its next run time, time zone included.
6. Name any run that was missed.
7. Check the first scheduled run, or name that check as owed and who does it.
8. Delete the old one later, with approval.

If step 5 or the first scheduled run fails, switch the new one off, confirm it is
off, then put the old one back on.

## Access changes

The [AI usage policy](ai-usage-policy.md) does not allow the agent to change access
controls or permissions, a firewall rule included. Prepare the exact change and its
undo, and hand it to the user to perform.

## Delivery

There is no branch, commit or pull request. Do not create a repository to hold the
work unless the user agrees. The handoff names every changed path, task and
setting, where the way back is, and how to undo the change.
