# xcsv — what the human said

**Verbatim, append-only.** The human's statements about this rewrite, in the
order he made them. Nothing here is an agent paraphrase. A new statement is
appended with its date; an old one is never edited. The agent's own state is in
`.agents/agent-notes-secretary-4.md`.

**One substitution:** the work project's name is replaced with
`[the work project]`; this repository is public and employer project names may
not appear in it (`doc/personal-data.md`). The meaning is unchanged.

## S1 — 2026-12-11

> Let's talk about rewriting xcsv. I thought I'd do it entirely manually, except for the tests, but I have a different idea now.
> At work (`[the work project]`) I have a workflow where I use AI as faster hands, but verify every single line manually.
> Something like this could work.
> One thing that's missing from how things are done at work is durable documentation of why decisions were made and in general what the vision is. We can do better.
>
> Since the scope is xcsv, keep relevant documentation there.
> For now don't remove existing code, but you can put it in a separate folder _within xcsv_.

## S2 — 2026-12-11

> Here's the overall plan:
> *Entirely replace previous xcsv with a version that I have a grasp on. I need to be able to look at any part of the code and at least find it familiar, if not entirely clear.
> *First we decide the API needed.
> *Smallest possible code without resorting to line noise. Supporting fewer features initially is good. Complexity is easy to add and hard to remove, so a minimal version is better than one that tries to handle all cases immediately.
> *Overall, code needs to be 90% how I would've done it, including the small details. For example, code I write is exceedingly concise, because it forces me to simplify.
> *I review every single line.
> *Code is written piece by piece and split into meaningful parts whenever it gets too complicated. This implies starting with just a single file, then factoring out concerns as they become clear.
> *Throughout the whole process, you remember the standing rules and persist them so a /new wouldn't cause you to lose important context.
> *I add standing rules as we go and don't want to repeat them.

## S3 — 2026-12-11

> I'll note that this is a higher standard than I apply at work, because at work I don't have full control over how things are done. Here I do, so I can let my preferences play out maximally and perhaps learn more.

## S4 — 2026-12-11

> Cut down on the documentation. All that's needed for now are 2 files:
> *One that tracks what I literally said.
> *One that persists agent state.
> Everything else is derivative and feels like bloat.
>
> For now don't assume anything about how I want xcsv to work. We'll discuss it from scratch and mostly reach the same place, but without pulling in any assumptions from the previous implementation.

## S5 — 2026-12-11

> So let's see. First the scope.
> XCSV has a few major usecases. Traveller has the most important ones, even though most of the code that will use xcsv won't be in traveller.
> The discrepancy is because of live projects being more important than tools. No tool can compare to a shipped product, even a product that doesn't make money. Tools are a way to get there faster, but their value lies only in how they affect the amount, quality, cost of the valuable output, which is whatever actually needs to be shipped. Therefore, if the amount shipped is 0, every amount of tools from none to all of them will be worth 0.
>
> Currently Traveller uses JSON for most serialization, with the notable exception of chat, since that one fundamentally doesn't work well with JSON.
> Even the things that work are not optimal.
> Overall, in cases where deep recursion is not needed, CSV for a given set of data will always be smaller or the same in size compared to an equivalent JSON representation, while remaining easy to parse with programs.
> If there is more than one piece of data with shared headers, CSV becomes more efficient and will remain so.
> JSON is only good in that deeply nested data remains readable, which won't be the case with CSV.
>
> Therefore, in the long term I want Traveller to use CSV for 3 main things:
> *Chat logs - already does, but will switch to xcsv eventually.
> *Logbase - a separate system, but one that hard crashes on SSDs cause only minimal and clearly scoped damage.
> *Network traffic - cutting down on network usage is always valuable. This alone isn't worth using csv, but once available it can be used without necessarily spending much effort.
>
> The use-cases therefore are essentially 3:
> 1. Just a way to send tuples. No headers, everything is just a token, properly escaped to make its meaning clear. Best for network traffic.
> 2. A way to send dictionaries, while only mentioning the field names once in the header. More efficient than JSON. Best for simple queries, but mostly equivalent to JSON. Not worth building a library for, but a natural thing to make if the library itself is in scope.
> 3. Long-running log with the potential to change the schema without editing previous data at all. Best for databases and timeline data. Anything that can best be expressed as a sequence of events.

## S6 — 2026-12-11

> Make a file in dev/xcsv for agent state related to the xcsv rewrite in particular. This file will be committed for historic reasons in the end or once per day, but I won't review it. Its purpose is to make it so /new wouldn't cause you to lose important context. Adjust it as necessary without me having to tell you explicitly.
> 1. Allowed and escaped. No raw newlines.
> 2. We'll get to it. Generally, I'd default to entirely empty fields being treated as null. Empty strings can be expressed as empty quotes. Field emptiness cannot be determined at all in raw mode, because raw mode doesn't know what headers are, it just sees tokens.
> 3. Foreign CSV doesn't matter, but we won't actively try to do things that break it either. If it's cheap to support we do, but not to any serious degree of effort.

## S7 — 2026-12-11

> I changed my mind about agent state. Commit it whenever anything in xcsv is committed. That keeps the historic record more clear.
> Comments are allowed and they are a single token that starts with // and ends with the end of the line. Therefore, there can be no other tokens after a comment on the same line.
> For quoting, prefer the ordinary csv mechanisms when available. If anything extra needs quoting, prefer most common quoting mechanism. For newlines that's \n for example.
