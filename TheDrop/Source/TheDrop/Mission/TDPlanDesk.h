// THE DROP - the sheet on the map table, as plain logic (no engine types): which rows it has, what each of them may be turned to, and who says what is wrong with
// it when he puts it to them. UI/STDPlanTable draws it.
#pragma once

#include "TDPlan.h"

#include <string>
#include <vector>

namespace TD::Mission::Plan
{
struct Row
{
	enum class Kind
	{
		When,      // one of the windows
		Moss,      // he comes, or stays by the radio
		Thing,     // Index: who carries it
		Line,      // Index: a pitch, and the rope on it
		Bearer,    // Index: a rope that begins further down, and who brings it there
		Sign       // that is it: put it to them
	};
	Kind What = Kind::When;
	int Index = 0;

	bool operator==(const Row& O) const { return What == O.What && Index == O.Index; }
};

class Desk
{
public:
	Desk() : Desk(FirstExpedition()) {}
	explicit Desk(const Tables& InTables) : T(InTables), C(Blank(InTables)) {}

	Tables T;
	Choice C;

	std::vector<Row> Rows() const;
	Row Here() const { return At; }
	int Where() const;                 // the number of that row, from the top
	void Go(int Steps);                // down and up; past the end one comes out at the other
	void Jump(int Way);                // to the first row of the next or the last part of the sheet
	void Put(const Row& R);            // if there is such a row
	void Turn(int Way);                // the next or the last thing this row can say
	// What is wrong with the plan as it stands, the gravest first.
	std::vector<Problem> Ask() const { return Check(T, C); }
	// Laid down again after he has cut a rope: the plan stays, the new rope gets a place in it.
	void Take(const Tables& New);

private:
	Row At;
	void Settle();
};

// Who says it, and what: "Moss", "That's 4 metres short. ..."
struct Remark
{
	std::string Who;
	std::string Line;
};
Remark Says(const Tables& T, const Problem& P);
Remark Agreed();                       // when nothing is

const char* NameOf(Carrier Who);       // "Eli"; "stays here" for Stays
std::string Clock(int Hour);           // hours from six in the evening: "22:00"
}  // namespace TD::Mission::Plan
