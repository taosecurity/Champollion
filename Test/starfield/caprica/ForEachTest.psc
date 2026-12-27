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
