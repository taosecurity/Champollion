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

; A condition and a separate statement or If are not an "and"
Function IfThenCall(Int stage)
	If stage == 10
		SetStage(stage)
	EndIf
EndFunction

Int Function IfInsideWhile(Int a, Int b)
	While a == 0
		If b == 0
			Return 1
		EndIf
		a = b
	EndWhile
	Return a
EndFunction

Int Function IfElseIfInsideIf(Datum item, Int a)
	If item.Id == 0
		If a == 1
			item.Id = GetStage()
		ElseIf a == 2
			item.Id = a
		Else
			item.Id = 3
		EndIf
		item.Amount = 1
	EndIf
	Return item.Id
EndFunction

Bool Function AndOr(Bool a, Bool b, Bool c, Int d)
	If (a && b) || (c && d > 1)
		Return a || (b && !c)
	EndIf
	Bool e = a && b && c
	d += 1
	While e && (a || b)
		e = SetStage(d) && c
	EndWhile
	Return e || SetStage(d)
EndFunction

; The instruction after an "and" or "or" is also the top of a loop
Bool Function AndBeforeWhile(Bool a, Bool b, Int d)
	Bool e = a && b
	While e
		e = d > 1
		d -= 1
	EndWhile
	Return e
EndFunction

; The instruction after an "and" or "or" also follows the other branch
Bool Function AndOrInBranches(Bool a, Bool b, Bool c, Bool d)
	Bool e = False
	If a
		e = b && c && d
	Else
		e = b || c || d
	EndIf
	If e
		SetStage(10)
	EndIf
	Return e
EndFunction

; The guard ends between the value and the Return
Actor Function ReturnInsideGuard(Actor akActor)
	LockGuard TestGuard
		If akActor.IsDead()
			Return None
		EndIf
		Data = new Datum[0]
	EndLockGuard
	Return akActor
EndFunction

; Events of another script, of this one and of its parent
CustomEvent TestEvent

Function Events(Actor akActor, ChampollionTest other, ObjectReference[] refs)
	RegisterForRemoteEvent(akActor, "OnPlayerLoadGame")
	RegisterForRemoteEvent(akActor as ObjectReference, "OnCellLoad")
	RegisterForRemoteEvent(refs[0].GetLinkedRef(), "OnActivate")
	UnregisterForRemoteEvent(akActor, "OnDeath")
	RegisterForCustomEvent(Self, "TestEvent")
	RegisterForCustomEvent(other, "TestEvent")
	UnregisterForCustomEvent((other as Quest) as ChampollionTest, "TestEvent")
	SendCustomEvent("TestEvent")
EndFunction

Event Actor.OnPlayerLoadGame(Actor akSender)
EndEvent

Event ObjectReference.OnCellLoad(ObjectReference akSender)
EndEvent

Event ObjectReference.OnActivate(ObjectReference akSender, ObjectReference akActionRef)
EndEvent

Event ChampollionTest.TestEvent(ChampollionTest akSender, Var[] akArgs)
EndEvent

; The type of an array
Bool Function IsArray(Var[] value)
	Return value is Form[]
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
