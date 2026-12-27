ScriptName ReleaseTest Extends Quest

Bool Function Check(Int i) DebugOnly
	Return i > 2
EndFunction

; A release build drops the call to Check, and its value seems to be one that was left in the same temporary before the loop.
Int Function Loop(Actor[] refs)
	Int i = 0
	Bool dead = refs[1].IsDead()
	If dead == refs[0].IsDead()
		i = 1
	EndIf
	While i < refs.Length
		If !Check(i)
			i += 2
		EndIf
		i += 1
	EndWhile
	Return i
EndFunction
