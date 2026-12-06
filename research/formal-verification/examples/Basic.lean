import Init

/-! Elementary educational examples of proof checking.
These are established facts, not claims of new research. -/

set_option warningAsError true

namespace ResearchExamples

theorem gap_telescopes (a b c : Int) :
    (b - a) + (c - b) = c - a := by
  omega

theorem add_commutes (a b : Nat) : a + b = b + a :=
  Nat.add_comm a b

theorem bounded_remainder (a m : Nat) (positive : 0 < m) : a % m < m :=
  Nat.mod_lt a positive

end ResearchExamples

#print axioms ResearchExamples.gap_telescopes
#print axioms ResearchExamples.add_commutes
#print axioms ResearchExamples.bounded_remainder
