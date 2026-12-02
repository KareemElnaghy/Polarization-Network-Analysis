# Tokenisation examples (polarization dictionary, Simchon et al. 2022)

Tokeniser: lowercase; drop lines starting with '>' (quotes); remove URLs and [removed]/[deleted]; tokens = runs of letters and apostrophes (edge apostrophes stripped); rate = dictionary tokens / all tokens.

## Example 1 (week 2016-04-25, r/politics)

```
Why is this even an issue? If this is the case, so what?
Upvote shit you want people to see, thats how it works. Its not Bernie supports faults that there are many of them here.
```
tokens: 36; matched (2): shit, people; rate 0.0556

## Example 2 (week 2016-04-25, r/politics)

```
I think we're kind of in agreement here. There are ton of polls about party affiliation and most put the parties at less than 30% each with democrats being a few percentage points higher than republicans.

And there absolutely are a lot of independents. Many are more inclined to regularly vote republican while many are inclined to regularly vote democrat. And then there is a smaller group in the middle that really does vote both ways regularly. 

But my point here was that because there are more democrats, they need less of the independents to win a majority. But they are still essential to ei
```
tokens: 106; matched (6): democrats, republicans, absolutely, republican, democrat, democrats; rate 0.0566

## Example 3 (week 2016-04-25, r/politics)

```
Well, it's a private company, so we actually don't have any "right", but the hypocricy is what gets me.

Facebook only bans the sale and trade of "prohibited items" (firearms, muzzle loaders, BB guns, paint ball guns, replica firearm), by **individuals**.  But businesses can still sell to their hearts' content.

So they are trying to look like a SJW but they want to keep the big box stores for the sweet sweet advertising income.
```
tokens: 74; matched (3): firearms, guns, guns; rate 0.0405

## Example 4 (week 2016-04-25, r/politics)

```
You're also swearing on the bits that say you can amend the constitution. 
```
tokens: 13; matched (2): amend, constitution; rate 0.1538

## Example 5 (week 2016-04-25, r/politics)

```
I agree with u to an extent. Currently if he went third party, it'd be handing the election over to the Republican party, Bernie wouldn't want to risk that. However, I think it would be great if him and trump both ran third party and duked it out against Hillary and cruz. Would really shake up both major political parties.
```
tokens: 60; matched (2): republican, political; rate 0.0333

