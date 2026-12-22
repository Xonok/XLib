# xcsv — what the human said

**Verbatim, append-only.** The human's statements about this rewrite, in the
order he made them. Nothing here is an agent paraphrase. A new statement is
appended with its date; an old one is never edited. The agent's own state is in
`AGENT_STATE.md`.

**Two substitutions:** the work project's name is replaced with
`[the work project]` and the developer's name with `[a developer]`; this
repository is public, so employer project names and other people's names may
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

## S8 — 2026-12-11

> An idle thought:
> Traveller is a handcrafted project that I value highly. Any code that goes into it needs to be something I can vouch for as if I had written it myself. Since xcsv is necessary for Traveller most of all, this is a critical constraint. Therefore, if the result of the rewrite makes me feel regret, it needs to be scrapped entirely and will probably be replaced with a handwritten version. This experiment is intended to avoid having to handwrite everything while still retaining control over the code.
> Essentially, if I can't say "I wrote it" without feeling iffy, then I didn't write it, AI did to a degree where I can't call it mine.
>
> Imports are to be treated as expensive. There is rough logic for how expensive somewhere in the Agents repo.
> Overall the key point is that adding an import to avoid 10 lines is generally not worth, no matter how efficient the imported solution is.
> The key exception is cases where someone else's code has characteristics that I can't reasonably reproduce. Anything cryptography-related falls into this category, because I'm not smart enough to do cryptography right and too smart to attempt to.
>
> [a developer] believes AI makes mistakes mostly in the big picture thinking and especially architecture. His approach to dealing with that is to first focus on function signatures and call graphs before anything else.
> We'll try that and see how much it helps.
> I call him the reluctant AI guy. He seems more trustworthy than the average person talking about AI, because he fundamentally doesn't believe in AI. It seems like his whole process is a way of carving out a space where he can believe, but with evidence.
>
> Let's start with the raw part. I want heavy test coverage throughout this project. Every edge case that we end up discussing needs to be expressed as a test so that it's repeatable. This avoids cases where issues creep back in due to changes in focus.
>
> Initially let's write just a single file: xcsv.py in the library root.
>
> The most important concern for now is tokenization.
>
> Tokenization is easy to test, so let's start with 2 functions:
> tokenize(line) -> list[token]
> test_tokenize() -> None
>
> I have strong opinions about types. Languages like C split the variable into a type and name. I prefer having names that map to specific types instead. Machine-verification is not in scope for this right now, but is something I want eventually.
> A token is string | null. It is a string if there were quotes, a null if there weren't any.
> A line is a string that either does or doesn't end with a newline depending on how the "lines" function in python works.
> A line is not nullable and passing a null or non-string line is simply wrong - error immediately. This will eventually be a typechecking concern, but for now we need to do it the stupid way, since I don't have a typechecking solution that I can vouch for in python. The one we have is AI-written and needs to be rewritten for the same reasons as xcsv.
>
> What tokenize does:
> *Split by commas
> *Handle quotes properly, like in ordinary CSV.
> *Commas within quoted strings don't count.
> *Returns a list of tokens.
> *The returned list is never None, but it can be empty.
>
> What test_tokenize does:
> *Runs tokenize on several inputs designed to validate or break it.
> *For each input, asserts the right behaviour - either a specific error, or a specific returned value.
>
> XTest will not be used before I deem it necessary, because it's an extra dependency.
>
> You can write the initial file and I'll see what I think of it.

## S9 — 2026-12-11

> Part of why I write things in such detail and include random thoughts is that this is the first iteration of a process I intend to standardize. When proper reference exists of my thought process, fewer details will be needed to start a similar process next time.

## S10 — 2026-12-13

> About process:
> *Remember my preferences in general. Will datamine this project later to find recurring issues with interpretation.
> *Treating Xonok as my name is always okay. It identifies me enough without being my real name.
>
> About code.
> *Reduce documentation. Good docs are minimal.
> *Define types.
> *Factor out stuff
> *Drop unquoted whitespace. Then it won't block comments.
> *Keep unquoted non-empty(after trim) fields as if they were quoted, with whitespace trimmed.
> *Need to accept all 3 newline options as input. Only omit unix style as output.
> *Move test cases into a separate file in fixtures. Case-result pairs. Raw input string and JSON as output maybe.
> *Consider if JSON can express output properly and what extensions might be needed.

## S11 — 2026-12-13

> Something I noticed: moving test data into a separate file is not always a good idea. It's a good idea here because the amount of data required to test CSV is huge and the format is simple.
>
> About code:
> *Keep folder tree depth minimal. Simpler that way.
> *Don't duplicate folder name in file name.
> *Trim every token in general. Anything outside quotes can be trimmed if it's whitespace. Newlines are special, so this doesn't apply to them.
> *The first test file is always test.py, adjacent to the API one.
>
> Consider file splitting a way of expressing concerns in a tree-like structure.
> Initially the whole tree of concerns should be one file.
> If that file grows beyond some limit, look at its concerns and factor out the biggest one into a single extra file.
> Reasoning:
> *Code file complexity grows at a faster than linear rate with file size.
> *Every extra file adds a flat amount of complexity.
> The same repeats on the level of files and folders:
> *Amount of files in a folder adds complexity at a faster than linear rate.
> *A folder has a flat complexity cost.
> *Every step deeper has a higher complexity cost.
>
> This suggests treating code structure as a way to minimize an abstract measure of cost in the form of perceived complexity. This is easy to get wrong if you follow it too simply.
> These mechanical rules are just an approximation.
> What's more important is the intent behind them, which is harder to pin down, but is roughly:
> *All code takes some mental space to understand.
> *Clearly visible patterns make it take less space, because the mental picture becomes a compressed representation that drops redundant information.
> *Real complexity is not redundancy and can never be dropped without causing issues.
> *Real complexity is expressed in the constraints that must be followed, so in other words the concerns.
> *Therefore, code with more concerns is harder to understand.
> *Working with code that exceeds mental capacity means concerns are dropped even if they shouldn't be.
> *A hierarchical approach to dependencies forces all concerns to flow one way.
> *Therefore it becomes possible to isolate concerns from each other and thus work at a higher level of abstraction.
> The mechanical rules are a thinking aid to point at problems deeper down and should not be used for diagnosis, only for detecting issues.
>
> This is some of the deeper reasoning behind API files and other orchestrators.

## S12 — 2026-12-13

> Something to consider regarding agent state...
> In voidwake, the agent state tends to grow without limit. This suggests deepseek 4.1 flash at the very least and maybe most models in general are unlikely to purposefully avoid the degradation that comes from feeding in too much state.
> This suggests it's necessary to manage the complexity of that as well. I won't give precise guidelines about it for now, but you should make sure that doesn't become a problem. Main way I foresee it happening is that even if I give you a general guideline to avoid it, you might simply pass over it when focusing on something else. If that happens too many times, performance will degrade as bloat and conflicting thought processes build up.
>
> It seems we're mostly past the stage of obvious structural defects.
> I'll take a look with neovim, since lazygit in a half-size window is too cramped.
>
> Current code is acceptable, but not yet great. I'd say what it needs is simplification and clarity.
>
> Code review:
> *Function names say what, implementations how, comments why(only if surprising).
> *Docstring explanation is fine in API, but put it right before function definition, not inside.
> *For very short guards, make them single-line. Especially valuable when multiple in a row, since it turns separate if blocks into a simple block of "if this, do that".
> *For non-trivial functions, avoid mixing abstraction layers.
> *A longer function gets more complex the more distinct parts it consists of. A long list of var[x] = y is fine - condenses mentally into a block.
> *Every change in pattern breaks momentum, staying on the same abstraction layer maintains it.
> *Calling a function is indirection, which increases complexity in a flat way, but slows the above-linear increase that multiple distinct parts in a function cause. Best when many lines of code can be grouped into a clear operation. This is an example of narrow interface, deep implementation.
> *If tracing functionality requires going multiple functions deep, each step is more expensive than the last.
> *Empty lines serve are a hard break. Use them minimally, but do so when it's necessary. Usually avoid in favor of better naming.
> *A hard break prevents reading the parts before and after as the same block. Best used when not doing so would be confusing. Usually not necessary that often.
> *A shorter piece of code with the same functionality is generally superior, unless it's harder to read.
>
> Theoretical examples...
>
> Bad(too many lines):
> a = {
> 	b: c
> }
> Good(nice and compact):
> a = {b:c}
>
> Bad(line too complicated:
> a = {b:c,d:OtherLib.mod.foo(1,"x",9),f:g,h:i}
> Good(cleaner pattern, but feels like 2 patterns jammed together):
> a = {
> 	b: c,
> 	d: OtherLib.mod.foo(1,"x",9),
> 	f: g,
> 	h: i
> }
> Better:
> foo_var = OtherLib.mod.foo(1,"x",9) #long pattern-breaking statement separated
> a = {b:c, d:foo_var, f:g, h:i} #dict became simple, meaningful pairs grouped.
>
> Bad:
> Pythagorean_Triangle_Formula(first_side,second_side) -> c
> 	first_side_squared = first_side*first_side
> 	second_side_squared = second_side*second_side
> 	third_side = sqrt(first_side_squared+second_side_squared)
> 	return third_side
> Faults with it:
> *Function name reads as a sentence, trying to carry the whole weight of its context on its own.
> *Function name contains capital letters and _, requiring me to press shift every time I have to use it.
> *Function name is long - adds significant size to all places calling it, forcing second-order decisions like extra lines. In short, the caller loses some control over code shape by having to deal with it.
> *Long names that don't add much meaning, including the function name.
> *Overly long names make structure hard to parse. Wall of text in code form, most of the screen space is names.
> *Since everything is long, it forces extra lines in the implementation, making surrounding context harder to keep in mind.
> Good:
> hypotenuse(a,b):
> 	return sqrt(a*a + b*b)
> Why it's good:
> *Boring, won't surprise anyone.
> *Formula is clearly visible.
>
> Code is often produced to be maximally simple for a beginner. However, beginners quickly stop being beginners, so accommodations made for them can easily backfire for everyone else.
> Expecting more than the absolute basics from a reader is good. The initial learning bump can pay for itself if it leads to a clear understanding of standard rules that apply everywhere.
> This means that good code structure enforces a learning requirement, but whatever learning it requires is minimal and broadly applicable.
> The bad version of this rule would be when there are multiple competing systems, or when refactoring is neglected, such that any reasonable amount of learning won't get a reader up to speed. Learning might be offered as a benefit then too, but that learning would be fake and meaningless, because the point of learning is the ratio between effort and payoff. If effort is high and payoff overly specific, then the learning is low-value and more likely to deal mental harm than to improve productivity.

## S13 — 2026-12-13

> Regarding abstraction, consider implicit abstraction as real too.
> The function name is a clear signal of the expected level of abstraction. If it doesn't match the implementation, then either the name or the implementation is faulty.
> I'll annotate the tokenize function line by line with my thoughts. ("#x:")
> Done.
> Overall impression: a few questionable decisions, but mostly sane structure and abstractions.
> Most of my comments are simply notes about what the code does.
> Some represent my overall views, not just feedback on this specific piece of code. Those should end up in intent.
>
> After you've understood my feedback you can address and remove the comments I added.
>
> Regarding very short guards, the "very short" part is important. When I look at the following line my eyes grasp it as multiple chunks, so it doesn't feel short enough to apply the rule. This is mostly because of the length.
> if not isinstance(line, str): raise TypeError(f"line must be a string, not {type(line).__name__}")
> Error messages in general tend to cause a guard to surpass the length limit, thus forcing a separate line. That's not an issue, it just means the very short guard clause doesn't apply.
> The best example of the rule in action is something like:
> def foo(a):
> 	if a is None: return
> 	...
> In this example, a newline would make it more complex, not less.
> In my head the rule is a combination of a few factors:
> *Complexity - If I don't understand the line at a glance, then even a short line will fail the criterion.
> *Length - the rule can never apply if my eyes need to move in order to read the full line. "At a glance" requires that it fits within the focused part of my field of vision.
>
> Unpacking complexity a bit further, if the pattern in the if isn't one of the common patterns that my mind treats as a symbol, then I can't read it as a set of 2-3 "tokens". Having to parse it for meaning makes it more effort than a glance, therefore fails the check.
> There are cases where this leads me to turn the condition into a variable that I compute beforehand on a separate line. Then a condition that requires parsing can be turned into a simple statement. For example:
> is_owned = Access.ship.get(cname)
> is_here = Position.ship.is_at(shipname,x,y)
> is_valid = is_owned and is_here
> if not is_valid: return

## S14 — 2026-12-13 (code review annotations)

The human's `#x:` annotations from `dev/xcsv/xcsv.py`, kept verbatim where
they state general views rather than notes on what this code does. The code
comments themselves were removed after the feedback was applied.

**On the type block:**

> I'd prefer "line = str" here too. This is fighting python a bit, but I'll explain it a bit.
> x: longer explanation
> I prefer to avoid redundancy. Often languages with required types create boilerplate in the form of "typename typename_a = val".
> However, the name of a variable might already suggest its type, so when possible I'd like to treat the name and type of a variable as the same thing.
> With a few standard contextual aliases this would make a separate type annotation unneeded in common cases.
> Therefore most of a codebase could be made to work without explicit type annotations, while still stating what the expectation is.
> Just like normal type annotations, this can become a lie unless enforced.
> I intend to mechanize this eventually when I make a typechecker library.

**On the loop:**

> most generic loop type, least informative. Might be the right choice anyway. EDIT: it's the wrong choice in this case. See #LOOP_TYPE below.
> strange to put it here. Since the loop end condition is entirely clear, it should be in the loop definition, not handled here. #LOOP_TYPE
> this should be "return tokens" #LOOP_TYPE

**On multiple returns:**

> multiple return is properly used - would be an issue if one of the params was discarded in some cases.

**On `line.find('"', i)`:**

> x: needed to read the docs
> Apparently the second parameter is the place in the string to start from.
> Due to the function name, I'd say this is a surprising way to use the function.
> Deserves a why comment or should be replaced with a similarly short alternative that doesn't confuse.

**On the doubled quote:**

> Looks like it keeps the quote. I'd not do that, since it's different from ordinary python strings then.

## S15 — 2026-12-13

> 1. By the context I thought that the quotation mark being kept wasn't an escape quote, but instead just the end quote of a string. Quote escaping is fine.
> 2. You have a good point regarding the repo style. I guess until I have the typechecker I'd use a silly but clear pattern like line: line, where the redundancy is at least explicit.
> Once the typechecker is available I'd remove the annotation, but keep the behaviour of erroring on a missing annotation, with the addition that an alias for the typename counts as a type annotation too.
> One detail: I wouldn't apply the same logic to inbuilt types, since that would break things like isinstanceof.
> A line is just a string, but it's a string with semantic meaning beyond the ordinary. That's what makes the alias useful.
> In stronger languages, this would automatically check my assumptions. I.e. 2 different types that are essentially ints in the end could error when used instead of each other, since despite being programmatically coherent it's still logically incoherent.
> Part of the point of writing the type checker is to add this kind of functionality to python.
>
> In any case, the current state of tokenize is useful.
> I went and annotated test.py too.

## S16 — 2026-12-13 (test.py annotations)

The human's `#x:` annotations from `dev/xcsv/test.py`, kept verbatim where they
state general views. The code comments themselves were removed after the
feedback was applied.

**On the error map:**

> I'd group the dict keys with values, as explained previously.

**On the case path:**

> defensive programming against cwd being different. Don't. Expect test.py being run from the folder it's in instead.

**On comma spacing:**

> I'd group variables here: "for line,expected in cases:"
> I'd not use a space inside the function call. As long as variables don't contain dots this isn't necessary.
> When a dot is present in this situation, the space would be necessary, or the variable would need to be rebinded first to avoid the dot.

**On `isinstance`:**

> isinstance suggests expected can be something else than a dict.
> if all it can be is dict or None, check for None directly instead.

## S17 — 2026-12-13

> I'd say i should be fine as a loop index, but not a function parameter.
> Function parameters should prefer semantic names, unless they are on the math side where not doing so is the norm.
> The semantic name for "position in..." is idx. It's still short, but more informative.
>
> If expected can be many things, then a union of types would make sense, as would explicitly handling the cases and adding an else for "the world fell out from under us" style cases.

## S18 — 2026-12-13

> The current state is good. You can commit.
> Next session there will be some code movement and writing the next API function.
> There are multiple reasons for a new session:
> *Context usage is at a point where it makes sense to clear it.
> *A fresh session tests how much is lost when I use /new. If the process is set up right, I expect that even without explicit prodding you'll know to persist whatever state is needed.
>
> The next session's success case is:
> *Most(>50%) of this session's issues not reoccurring on the next piece of code, which would suggest that persistence is handled right. Progressively increasing trust outcome.
> The next session's failure case is:
> *Most issues reoccurring(80%+) and needing me to prod again. Low trust outcome, suggesting need for process improvements, or constant supervision.
>
> Anything in between is at least iterative improvement.

## S19 — 2026-12-15

> The code move to start with is to factor the current code out of the API file. It was a good place to write it, but now we need space for the next one.
> tokenize is nicely self-contained logic, so put it as a single file in the _ folder and add an API wrapper in the API file.
> By API wrapper I mean:
> *For each function that should be available from outside, add a function that simply calls the internal file's version and has an identical header. This way the parameters are clearly visible.
> *If something extra needs to be said, say it right before the header. Generally avoid it, since having to do that means the signature didn't carry all relevant information. Sometimes the signature can't, which is why this rule exists.
> *Define the types in both files, don't mirror them.
> *Mirror errors if there are any. Currently there aren't.
> *Add a docstring at the very start of the API file, before any imports. This docstring should start with a section that explains very shortly what's going on and then lists the main things in the API, with short human explanations in the same line using a dash.
>
> The reason to do the code move this late is that it delays decisions for as long as reasonably possible, thus enabling us to make maximally good decisions about a key longterm concern - code structure.

## S20 — 2026-12-15

> My explanation is meant as a loving and more accurate representation of the architecture of libraries in XLib. Treat it as a more accurate expression of intent than the previously written down rules, which were written as an AI paraphrase of my intent when I experimented with autonomy and wanted to see how far AI can go on its own.
> The current project is meant as a more realistic workflow - one where my intent can be more detailed while still getting a speedup and (as I've discovered) a quality increase from letting AI write code.
> The quality increase is the surprising part. It seems to derive from AI being worse at writing things how I want them initially, which then prompts me to think through and document things more explicitly, thus bringing things to a place where AI actually is good - following clear rules.

## S21 — 2026-12-15

> As usual, I want to review changes, which is the reason to not make a commit immediately after finishing a piece of work.

## S22 — 2026-12-15

> tokenize is a short enough word that it doesn't need to be shortened when moving code to _ folder.
> For test.py, import internals directly if needed. Avoid path hacks, since the locations of files relative to test.py are known.
> Essentially, test.py can be an alternative main that runs tests instead of exposing API.
>
> Is using ._ instead of _ necessary due to some consideration?

## S23 — 2026-12-15

> On the other hand, when importing a file you should import the file as a whole, not its names. The point is that it maintains a connection to where things come from, so a name defined outside is distinct from a local name,
> Therefore, when I say test.py should import internals directly if needed, I mean internal files, not specific names from internal files.

## S24 — 2026-12-15

> Hm, I'd like to avoid the alias if possible, since it prevents or complicates merging multiple imports into a single line.
> It seems the simplest solution would be to prepend _ to files in the _ folder, which feels weird, but would avoid the alias.
> An alternative would be to rename the file in some other fashion, but I like how self-contained it currently is.

## S25 — 2026-12-15

> You can commit now.
>
> About serialize...
> The name "serialize" works for me.
> I'm not entirely sure if taking in a list is the best option. I see an opportunity to use destructured parameters instead for convenience. That would simplify the function's usage.
> A separate version that takes in a list can be provided if that format is useful enough.
> Let's talk about what serialize would need to do.

## S26 — 2026-12-15

> Overall I favor keeping code simple. If deciding whether to quote the value is a significant complication, one option of dealing with it would be to always quote. However, it seems the various reasons that enforce quotes could perhaps be expressed in a way that makes the whole check a couple lines. In that case, judging case by case would be superior.
> Since the input expectations are really simple, it might be possible to have a short check that errors when any parameter is bad and says which one it was, possibly by index, since a bad parameter isn't necessarily printable.
>
> 1. Agreed on \n and \\. I'd say \r gets escaped too. Only in quoted fields.
> Don't initially touch tokenize. Make serialize correct, then make sure tests catch the issue. Fixing tokenize is a separate piece of work, even if short.
> 2. That's a good point. I'd say the average use-case should not try to be too smart, so comments need to be identified in some form. Perhaps the simplest way is a wrapper for input that needs to be treated as a comment.
> That is, input that needs to end up as a comment can be passed through a function that packs it into something the system understands as a comment, then passed in normally.
> 3. I'd say yes.
> 4. What's passed is just a parameter, so the None case isn't logically very distinct from a single-field case, except for the specific way it happens to get encoded. Is there any reason to not do it like that?
> 5. If something can easily be coerced into a string, it should be. The ones to reject are those that can't be, or where it seems entirely wrong to do so.

## S27 — 2026-12-15

> Treat spaces as a block break. Putting them between all functions suggests every function is a world unto itself.
> For xcsv, it would make sense to keep functions of the same mode(raw,dict,parser) together in the API.
> Within internal files it would make sense to group by layer. Often there are 2 layers, sometimes 3. The maximal version for very complex cases should be blocks something like:
> 1. Functions to export into API. Complex ones would be high-level orchestrators.
> 2. Suborchestrators. Just one layer of those at most. If more are needed, it suggests the file is too big. Usually even one layer is too much, so this is the optional block.
> 3. Helpers that aren't directly used from the outside.

## S28 — 2026-12-15

> The serialize file doesn't seem to have the grouping done yet.
> I avoid text as a variable name and instead use txt because of how it's slightly special in JS. It's also shorter that way, though that doesn't matter much.
> Regarding comments, I don't want the comment wrapper to require an explicit "//" from the user, because that creates a way for the user to do it wrong and doesn't seem to provide any benefit.
> Within reason, make invalid states unrepresentable.
> _encode disagrees with the value type from above.
> Also, token is for me a string-only variable name, so when value can be anything other than a string or null it feels wrong to see "token: value"
>
> Regressions according to my constraints from the previous session:
> *The guard in the serialize function is one-line, but the error message makes it too long for that.
> *"for idx, token" has an extra space.

## S29 — 2026-12-15

> Seems good. You can commit. Then I'll use /new and we'll talk about tests and tokenize.

## S30 — 2026-12-15

> Let's continue xcsv.
> The first thing to do is to have a code move for tests just like we had with tokenize. The test.py function needs to remain the orchestrator. It's the implementation that should leave.
> The folder for tests should be called "test" and test.py should import it without any path tricks.
> Since there is a roundtrip test, it would make sense to use a single file for the implementations of both the tokenize and serialize tests.

## S31 — 2026-12-15

> 1. The right solution would be one that doesn't force things one way or the other unless it needs to. I'd say the simplest solution might be treating all input data as entirely raw. That is, inputs could contain things that need escaping, which get escaped, and the rest remaining as it was. That would imply a best-effort approach to parsing existing CSV, but need not mean that writing it is an issue.
> 2. Yes.
> 3. Choose based on point 1.
> 4. Choose based on point 1.

## S32 — 2026-12-15

> I feel like the distinction between an empty line and a line with None is irrelevant in the raw mode. Raw mode doesn't know or care how many tokens there should be, so treating None as [] makes sense.
> The one edge case to be careful of is what to do about the very last newline. I'd say that a newline is generally part of the line, so the very last newline doesn't immediately mean an empty line.
> This also implies that if a file is entirely lacking a final newline, then that should be transparently added once we get to a mode where it matters.

## S33 — 2026-12-15

> It seems there's currently a conflict regarding what exactly a comment is.
> Serialize needs to know what is or isn't a comment, because adding something that starts with // in quotes is different from adding a comment.
> Tokenize has a similar concern, since reading from the stream, the knowledge of what is a comment might disappear.
> I'd want comments to not be an issue for an average consumer, but I also want them handled properly when writing, so that they can actually be written purposefully.
> Currently it seems the code forces a trade - either everything starting with // is a comment, or nothing is.

## S34 — 2026-12-15

> I'd say the empty string situation needs tweaking.
> The right mapping is:
> *tokenize(None) -> []
> *tokenize("") -> [None]
> *tokenize(",") -> [None,None]
>
> This removed the 2-to-1 mapping and thus makes everything roundtrippable.

## S35 — 2026-12-16

> In _serialize, I'd move the serialize function above comment, since comment is meant to be used with it. It's the same reason that puts helpers below - reading helpers means not having the context that they're relevant in.
> I see that comments are not encoded. That might be the right solution, but let's analyze it to be sure.
>
> Is it reasonably possible to have the definition of value automatically match with what's checked in _encode? If doing so is a hack, it's not worth it, but if an elegant solution exists it would perhaps be an improvement.
>
> needs_quote is too long. I'd shorten it and make it more legible by keeping the line, but factoring the conditions into named checks right before.
> Essentially, needs_quote would become a compressed expression of what is being tested, not how.
> The how would be separate variables whose purpose is to give things understandable names.
>
> I guess I still have doubts about the details of how to escape slashes, but I'm not necessarily sure if I know what improvement would look like or whether the current form is really bad, or just something I don't fully understand.
> The key insight is to think about why we escape slashes. We escape them because some of the things CSV depends on are encoded in that way.
> So really we don't care about slashes at all, we care about the underlying characters: newline, carriage return, quotation mark.
> Even slashes themselves don't necessarily need to be escaped. The escaping is just a way to defeat parsers that convert a slash + something into a codepoint, not a general need to escape everything that contains a literal slash.

## S36 — 2026-12-16

> Something to consider for roundtrippability: non-american unicode like with Boötes and 日本人(or any word with chinese characters really).
>
> With that said, chances are we won't have much issue with unicode unless python happens to be triggerhappy.

## S37 — 2026-12-16

> There are some unnecessary spaces after commas. The rule is to not add a space except for readability or grouping. An example of 2 excess spaces:
> "txt, i = _quoted(line, )"
> The space before "end" in "return line[idx:end].strip() or None, end" is confusing, because it suggests the part after the or isn't a single group.
> Add a why comment about the slash thing.
> There is at least one place where an if is on line line but too long. It's:
> if not line or line.endswith(","): tokens.append(None)
> You can gradually see whether there is a derivable logic for how long an if needs to be to fail the "very short" criterion.

## S38 — 2026-12-16

> Generally, I'd say I'm getting too much into the weeds by now. I can't find any substantial faults anymore, so if there are any, it's likely more on the obscure side that I'm unlikely to notice anyway.
> What saves things for me is that the remaining code is unlikely to require touching those files. If this holds true, the abstraction of the raw layer holds and I can stop thinking about the exact details.
> This is similar to code I've written myself in the sense that I won't remember every last detail, but if I've done a good enough job I won't have to.
> If I could somehow believe that a piece of code never needs to be read again, I would not care about its structure. The reason I care is that in practice that's not something I can rely on.
>
> Is the raw layer done with this? Assuming we treat it as a useful piece on its own, it should be enough for a release if it's fully done.

## S39 — 2026-12-16

> 1. You can commit.
> 2. You can add documentation. Explain the readme issue.
> 3. I'd say remove the old ones, since they're not in use anywhere as far as we know.
> 4. Have it run test.py.
>
> About comment edges:
> *Trimmed whitespace - I'm fine with that.
> *Directly constructed Comment with newline - would moving the validation into the constructor fix it, or would that break something?

## S40 — 2026-12-16

> I guess don't commit before we finish this discussion.

## S41 — 2026-12-16

> "This library(xcsv) is hand-written and reviewed line by line. AI acts as hands
> under that review and does not edit it independently.
> Its spec and its tests follow the same process."
>
> This is slightly confusing. I'd say there needs to be standard phrasing for the case between "hand-written" and "ai-written", since right now it kind of says that it's hand-written and also that it isn't.

## S42 — 2026-12-16

> The "middle case" in authorship lines doesn't match with the ordering of the cases. Should be "The last case's" since it is last in that list.
>
> Making a release and committing would be fine now.

## S43 — 2026-12-21

> Let's see. The table mode needs to essentially consist of:
> *A write method that takes in a schema and kw args for the key-value mapping.
> *A read method that takes in a schema and returns a dict.
>
> One constraint is that the schema is essentially a mapping between positional and key-based systems.

## S44 — 2026-12-21

> 1. Read takes a raw line and internally uses tokenize, unless there's something to gain from passing it tokens directly.
> 2. The table layer should have a helper for reading the schema line, probably. For anything not too complicated this should be enough.
> 3. Line must exactly match schema, except comments don't count and lines with only a comment don't count either. This error can be suppressed by a specific flag, in which case any structural error would end up in the dictionary with a specific key.
> The reading still emits values by line as a dict, with comments as a specific key unlikely to be written by accident. Whether comments are in the dict or not should be a flag, but I'm not sure which way the default should be. Let's say for roundtrippability it should be that they do remain in.
> Keys that start with _ don't count for the mandatory columns. When reading, a schema that doesn't include them will simply make the output not return those columns.
> 4. Comments handled as described above. Headers are a data issue, so they can't be standardized in content. Reschema is not an issue at this stage, since I'm assuming

## S45 — 2026-12-21

> 1. The schema helper returns the whole schema, including keys that start with underscores. Perhaps it should have an optional flag to not return the underscore ones, since the obvious next step for those who don't care is to drop those by filtering. Might as well allow the filtering as an option in the helper itself.
> 2. In order to keep the keys in data separate from the details of xcsv, I'd say any key that xcsv inserts on its own starts and ends with double underscore. This includes: error, comment
> Error messages are specifically for structural errors, i.e. errors specific to xcsv. Any more generic errors fall through and stop the program as usual.
> The error is a string.
> Structural errors need to be specific to xcsv, so error types will have to be defined, with CSVError(also defined here) as base.
> 3. Read should return a dict as usual. The alternative would be skipping, but I'm not sure whether that could be kept convenient, as it might result in situations where nothing at all is returned if the last line is a comment. Therefore, if that risk will be there anyway, might as well return a dict for comment lines.
> 4. Let's see. The constraint here is whether forgetting a key is the kind of error that's easy to make and hard to catch. XCSV could automatically catch it, but that leaves it unclear how to represent empty fields.
> I'd say it seems reasonable to require non-optional fields and throw an error if they're not provided. Empty fields can be represented as None, which I assume will ensure they're in the kwargs table.
> It can write comments as usual, no issue there.
> It should not write errors, since that creates a confusing situation where it's unclear where errors came from.
> 5. The header helper just reads a line and tokenizes it. Right now it looks like it could just be a wrapper over tokenize, with no behaviour of its own. Whether it needs behaviour of its own is unclear to me right now.

## S46 — 2026-12-21

> 1. Not mandatory applies to anything starting with _. The idea is that having a key starts with that is the standard way to make optional columns. I did that in hive armada and it worked fine.
> 2. The dict contains whatever results are available. Missing keys can't be provided, extra values can't be associated with keys, since by definition the associated key isn't in the schema.
> Hm, maybe the suppression should be a TODO comment with the constraint that we won't do it before there is an actual usecase for it. No need to make it complicated first thing in the morning.
> 3. All errors specific to xcsv and nothing else. Each particular kind of csv error is a subtype, so it could be caught separately if needed.
> Overall I want there to be a clean split between errors of wrong input and errors where the xcsv itself broke in some way.
> Having to track down internal errors in a program is not fun, so the error cases that can be caught should be and should be expressed in a way that makes sense for the domain.
> This seems to imply that the raw mode functions should have CSV errors too. Let's not do that right now, but TODO comments are fine to add.
> 4. Extra kwargs are an error, yes. Optionals are anything starting with underscore.
> Comments carry the full comment text, except the starting // and surrounding whitespace. On this layer, comments don't need a class wrapper and probably shouldn't accept it, to keep things simple.
> Errors should not be passed back to write: error. If someone wants to do that, they need to remap the key to show that they're doing it intentionally.
> 5. We'll think about it.

## S47 — 2026-12-21

> 1. Optional headers function mostly as usual. The only way they are different is that a missing value for an optional doesn't break things and that they can be avoided in reading by adjusting the header.
> Hm, it seems the schema read helper can't be a pure wrapper over tokenize then, since schemas absolutely have to include positional information, but dropping optional headers would shift things.
> Therefore it seems the schema format must be a list of header-position pairs. Then dropping optional headers doesn't shift anything, which solves some of the edge cases.
> 2. Raw line.
> 3. You can think of the names. Just leave a comment so that I'd think them through when I get to review.
> 4. Okay, let's avoid stripping any extra whitespace in this case. There's no point doing extra work to make things harder to prove correct.
> 5. We can discuss it.

## S48 — 2026-12-21

> I think schema should just be a dict, to make it easier to use internally.
> 1. Yes. If the schema provided doesn't include a position, then nothing is returned for that position, since nothing can be. That's intentional.
> 2. Entirely omitted.
> 3. Let's make the schema format a dict. Sounds good otherwise.

## S49 — 2026-12-21

> Ah, for writing. In that case yes. It's also an example of why null should be treated as "not specified" instead of "specified, is null".

## S50 — 2026-12-21

> 1. For write, the kwargs need to include all mandatory keys, but their values don't have any such restriction. None is fine to specifically say "I know it's mandatory, but I have nothing to provide."
> 2. In kwargs, it counts as provided.
>
> I'd say "specified, is null" is something that simply can't be distinguished from "not specified". That seems fine.

## S51 — 2026-12-21

> For reading, when a field is required and is available, but null, the results should include it as None.

## S52 — 2026-12-21

> For consistency, read needs to return every key that the schema contains. Failure to return even one is an error, even if that key is optional. This is to avoid inconsistency about what is required. It would be annoying if dictionaries sometimes had a key and sometimes didn't.
> For writing, every position in the schema needs to be written in some form, even if that form is null. This is to avoid inconsistencies with line length. A truncated line is otherwise harder to distinguish from an intentionally shortened one. Let's just avoid intentionally shortening them, since a couple extra commas are not worth this much effort to avoid.

## S53 — 2026-12-21

> Comment-only lines stay the one exception. If there is anything before the comment, it's not a comment-only line.

## S54 — 2026-12-21

> For cases where a function has multiple arguments and they have type hints, I'd avoid the space between argument name and type hint.
> This is to group related information together.
> For cases where a value is also provided, I'd also remove the spaces between that and the preceding part.

## S55 — 2026-12-21 (table code review annotations)

The human's `#x:` annotations from `dev/xcsv/_/_table.py` and
`dev/xcsv/test/table.py`, kept verbatim. The code comments themselves were
removed after the feedback was applied.

**On `_/_table.py`:**

> Names are fine.
> I guess remove the TODO, since it's speculative anyway. We'll make whatever choices are necessary once they are, and no sooner.
> rename the comments flag to keep_comments
> the if tokens is an exit condition. Output is fully predictable if tokens is None, Therefore, guard.
> this sounds like failure to write instead of not allowed to write.
> if read as failure to write, leaves confusion - fail why?
> reword so reads properly.
> Forbidden fields should be distinct from excess fields in error type.

**On `test/table.py`:**

> test cases should be stored as data when reasonably possible.

## S56 — 2026-12-21 (more table review annotations)

More `#x:` annotations from `dev/xcsv/_/_table.py`, kept verbatim; removed
after the feedback was applied.

> overall, try to make names easier to read by putting the common part first.
> if error is last, then the noisy part of the error name is in a different position each time and can't be ignored when skimming.
> this principle isn't limited to the word Error. In general put the unsurprising parts first, so they'd visually chunk together when multiple lines have similar content.
> add guard for no tokens in general, to separate it from the comment case.
> the idea is that different guard cases should not be combined when a simpler preceding guard could be used instead.

## S57 — 2026-12-21 (more `_table` review annotations)

> names could be sorted futher. For example by treating Field and Row as the next level after Error.
> short enough to be one line.

## S58 — 2026-12-21

> 1. Header must not contain empty fields. That needs to be a straight error.
> Duplicate headers also not okay.
> Each specific error type needs to be a subtype of the main one. No hierarchy needed beyond that.
> 2. Add an error for the Comment object in particular, but as a separate pass also check types for what can be reasonably converted to string. Separate errors for comments and type issues.
> 3. Let's simply not allow write to return None. Treat cases that would otherwise require that as errors.

## S59 — 2026-12-22

> Update documentation as needed and commit.

## S60 — 2026-12-22

> Make a release and commit it.

## S61 — 2026-12-22

> 1. Do this.
> 2. Right, I mistyped. What I meant is the parser layer. The layer where reschema has any meaning, since it deals with files meant to last long enough that treating them as append-only is sensible.
