ScriptName ChampollionTest Extends Quest
{ One function for each decompiler fault that the round-trip test guards against. }

Guard TestGuard ProtectsFunctionLogic
Guard OtherGuard ProtectsFunctionLogic

Struct Datum
	Int Id
	Int Amount
EndStruct

Float Property Limit Auto
Alias Property TestAlias Auto
Datum[] Property Data Auto

; Operators of the same precedence
Float Function SubtractDifference(Float now, Float start)
	Return Limit - (now - start)
EndFunction

Float Function SubtractSum(Float a, Float b, Float c)
	Return a - (b + c)
EndFunction

Int Function DivideByProduct(Int a, Int b, Int c)
	Return a / (b * c)
EndFunction

Int Function MultiplyQuotient(Int a, Int b, Int c)
	Return a * (b / c)
EndFunction

Int Function Remainder(Int a, Int b, Int c)
	Return a % (b % c)
EndFunction

Int Function LeftToRight(Int a, Int b, Int c)
	Return a - b - c
EndFunction

Bool Function CompareComparison(Bool a, Int b, Int c)
	Return a == (b > c)
EndFunction

; A cast operator
String Function TypeAsText()
	Return "is a reference: " + (TestAlias is ReferenceAlias)
EndFunction

Bool Function NotType()
	Return !(TestAlias is ReferenceAlias)
EndFunction

; Guards
Int Function Locked(Int a)
	LockGuard TestGuard
		If a > 1
			Return a
		EndIf
		a += 1
	EndLockGuard
	Return a
EndFunction

Int Function TryOnly()
	Int r = 0
	TryLockGuard TestGuard
		r = 1
	EndTryLockGuard
	Return r
EndFunction

Int Function TryElse(Int a)
	Int r = 0
	TryLockGuard TestGuard
		r = 1
	Else
		If a > 2
			r = 2
		Else
			r = 3
		EndIf
	EndTryLockGuard
	Return r
EndFunction

Int Function TryElseTry()
	Int r = 0
	TryLockGuard TestGuard
		r = 1
	ElseTryLockGuard OtherGuard
		r = 2
	Else
		r = 3
	EndTryLockGuard
	Return r
EndFunction

Int Function TryElseReturn(Int a)
	TryLockGuard TestGuard
		If a > 1
			Return 1
		EndIf
	Else
		Return 2
	EndTryLockGuard
	Return 3
EndFunction

; GetAllMatchingStructs
Int Function Matching(Int id)
	Datum[] found = Data.GetAllMatchingStructs("Id", id)
	Return found.Length
EndFunction

; Events added after Champollion 1.3.2's list was made
Event OnGameplayOptionChanged(GameplayOption[] aChangedOptions)
	Limit = 1.0
EndEvent

Event OnPlayerFastTravel()
	Limit = 2.0
EndEvent
