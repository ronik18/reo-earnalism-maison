"""Version 2 of the written-forms table: the same words in another written form match; the pairs an independent read
found version 1 wrongly counting stay errors."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import r_c1_forms_v2 as f  # noqa: E402

PAD = "alpha bravo charlie delta echo foxtrot golf hotel"


def errors(script, heard):
    return f.score(f"{PAD} {script} {PAD}", f"{PAD} {heard} {PAD}")["mapped_errors"]


def test_other_written_forms_of_the_same_words_match():
    for script, heard in [("one thousand six hundred seventy four kilometres an hour", "1674 km/h"),
                          ("one thousand six hundred and seventy four", "1674"),
                          ("twenty four times faster", "24 times faster"),
                          ("about twenty nine and a half days", "about 29.5 days"),
                          ("from minus 178 to plus 117 degrees", "from -178 to +117 degrees"),
                          ("six hundred million years", "600 million years"),
                          ("one third of a percent", "one third of a %"),
                          ("forty five degrees", "45 degrees"), ("forty five degrees", "45\u00b0"),
                          ("one point three milliseconds", "1.3 milliseconds"),
                          ("eighty six thousand four hundred seconds", "86,400 seconds"),
                          ("ten kilometres", "ten kilometers"),
                          ("a few percent", "a few per cent"),
                          ("times ten metres", "x 10 meters"),
                          ("the twenty ninth day", "the 29th day"),
                          ("in twenty fifteen", "in 20 15")]:
        assert errors(script, heard) == 0, (script, heard)


def test_changed_values_words_and_order_stay_errors():
    for script, heard in [("five", "two three"), ("six", "one two three"), ("forty", "twenty twenty"), ("seventeen", "seven ten"),
                          ("ninety nine", "nineteen eighty"), ("one hundred nine", "nineteen ninety"), ("fifty", "thirty twenty"),
                          ("eighteen", "three point fifteen"), ("second", "one first"), ("twenty four", "four twenty"),
                          ("one million two thousand", "two thousand one million"), ("five twenty", "25"),
                          ("15", "1 5"), ("1 5", "15"), ("2024", "20 24"), ("38", "3 8"),
                          ("5", "zero five"), ("five degrees", "plus 5 degrees"), ("plus five degrees", "5 degrees"), ("100", "hundred"),
                          ("nowhere", "now here"), ("notable", "not able"), ("therapist", "the rapist"), ("away", "a way"),
                          ("degree", "degrees"), ("degrees", "degree"), ("kilometre", "kilometres"),
                          ("twenty nine and a half days", "29 days"), ("thirty thousand years", "thirteen thousand years"),
                          ("two hundred kilometres", "two hundred miles"), ("minus 178 degrees", "178 degrees"),
                          ("the brakes on the bus", "the breaks on the bus"), ("forty five degrees", "54 degrees")]:
        assert errors(script, heard) > 0, (script, heard)
