"""Calculate Curry's empirical probabilities and verify Bayes/binomial results."""
from pathlib import Path
from collections import Counter
from fractions import Fraction
from itertools import product
from math import comb,isclose,prod
import csv
import hashlib
import json

ROOT=Path(__file__).resolve().parent
source=ROOT/'stephen_curry_shots_2023.csv'
with source.open(encoding='utf-8-sig',newline='') as stream:
    raw=list(csv.DictReader(stream))
assert len(raw)>0
assert all(row['result'] in ('True','False') and row['lead'] in ('True','False') for row in raw)
assert all(row['shot_type'] in ('2','3') for row in raw)
assert all(row['team']=='GSW' and row['season']=='2023' for row in raw)
assert all(all(value.strip() for value in row.values()) for row in raw)
n=len(raw)
made=[row for row in raw if row['result']=='True']
leading=[row for row in raw if row['lead']=='True']
m=len(made);l=len(leading)
groups={kind:[row for row in raw if row['shot_type']==str(kind)] for kind in (2,3)}
attempts={kind:len(rows) for kind,rows in groups.items()}
makes={kind:sum(row['result']=='True' for row in rows) for kind,rows in groups.items()}
leads={kind:sum(row['lead']=='True' for row in rows) for kind,rows in groups.items()}
p_made=Fraction(m,n);p_lead=Fraction(l,n)
p_type={kind:Fraction(attempts[kind],n) for kind in (2,3)}
assert sum(attempts.values())==n and sum(makes.values())==m and sum(leads.values())==l

def binomial_probability(trials,successes,p):
    """Probability of exactly successes successes in independent trials."""
    return comb(trials,successes)*p**successes*(1-p)**(trials-successes)

binomial_make=binomial_probability(4,3,p_made)
binomial_three=binomial_probability(5,4,p_type[3])
# Independently enumerate every success/failure order as a check on the binomial formula.
for trials,successes,p,expected in [(4,3,p_made,binomial_make),(5,4,p_type[3],binomial_three)]:
    enumerated=sum((prod(p if bit else 1-p for bit in sequence)
                    for sequence in product([0,1],repeat=trials) if sum(sequence)==successes),Fraction(0))
    assert enumerated==expected

conditional={}
for kind in (2,3):
    p_type_given_make=Fraction(makes[kind],m)
    p_type_given_lead=Fraction(leads[kind],l)
    # Bayes' theorem, explicitly used in both directions for the submission.
    p_make_given_type=p_type_given_make*p_made/p_type[kind]
    p_lead_given_type=p_type_given_lead*p_lead/p_type[kind]
    retrospective=p_make_given_type*p_type[kind]/p_made
    assert p_make_given_type==Fraction(makes[kind],attempts[kind])
    assert p_lead_given_type==Fraction(leads[kind],attempts[kind])
    assert retrospective==p_type_given_make
    conditional[str(kind)]={
        'attempts':attempts[kind],'made':makes[kind],'missed':attempts[kind]-makes[kind],'lead_true':leads[kind],
        'p_type':float(p_type[kind]),'p_type_given_made':float(p_type_given_make),
        'p_type_given_lead':float(p_type_given_lead),
        'p_made_given_type':float(p_make_given_type),'p_lead_given_type':float(p_lead_given_type),
        'p_type_given_made_bayes':float(retrospective),
        'p_made_given_type_fraction':str(p_make_given_type),
        'p_lead_given_type_fraction':str(p_lead_given_type),
        'p_type_given_made_fraction':str(retrospective),
    }
assert sum(Fraction(makes[k],m) for k in (2,3))==1
report={
    'shot_records':n,'made':m,'missed':n-m,'lead_true':l,'lead_false':n-l,
    'p_made':float(p_made),'p_missed':float(1-p_made),'p_lead':float(p_lead),
    'p_three':float(p_type[3]),'p_two':float(p_type[2]),
    'binomial_exactly_3_makes_of_4':float(binomial_make),
    'binomial_exactly_4_three_attempts_of_5':float(binomial_three),
    'conditional':conditional,
    'sha256_source':hashlib.sha256(source.read_bytes()).hexdigest(),
    'exact_fraction_checks':'passed','independent_binomial_enumeration':'passed',
}
(ROOT/'basketball_probabilities.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
with (ROOT/'shooting_counts.csv').open('w',encoding='utf-8',newline='') as stream:
    writer=csv.writer(stream);writer.writerow(['shot_type','attempts','made','missed','lead_true'])
    for kind in (2,3):writer.writerow([kind,attempts[kind],makes[kind],attempts[kind]-makes[kind],leads[kind]])
print(json.dumps(report,indent=2))
