ScriptName ForEachTest Extends Quest

RefCollectionAlias Property Ships Auto

Int Function Total(Int[] numbers)
	Int sum = 0
	ForEach Int number In numbers
		If number > 1
			sum += number
		EndIf
	EndForEach
	Return sum
EndFunction

Function Nested(Form[] parts, ObjectReference[] targets)
	ForEach ObjectReference target In targets
		ForEach Form part In parts
			target.AddItem(part, 1, False)
		EndForEach
	EndForEach
EndFunction

; The script uses the names that Champollion would give
Int Function OwnNames(Form[] parts, Int loopVar1)
	Int loopVar2 = 5
	Int sum = 0
	ForEach Form part In parts
		sum += loopVar1 + loopVar2
	EndForEach
	Return sum
EndFunction

; A FormList has methods where an array has instructions
Function OfFormList(FormList parts, ObjectReference target)
	ForEach Form part In parts
		target.AddItem(part, 1)
	EndForEach
EndFunction
