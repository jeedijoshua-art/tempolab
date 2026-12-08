import numpy as np

def estimate_meter(y, sr, beats):
    # Accent periodicity is useful evidence of grouping, not proof of notation.
    if len(beats) < 12: return None, None, [], [], 'Undetermined', 'Too few reliable beats to evaluate grouping.'
    width=int(sr*.10)
    accents=[]
    for t in beats:
        segment=y[max(0,int(t*sr)-int(.04*sr)):min(len(y),int(t*sr)+width)]
        accents.append(float(np.sqrt(np.mean(segment**2))) if len(segment) else 0)
    a=np.asarray(accents); mean=float(np.mean(a))
    if mean < 1e-6: return None,None,[],[],'Undetermined','No usable accent evidence.'
    # Penalize larger groupings: their extra parameters can fit noise.
    ranked=[]
    for n in (2,3,4,5,7):
        means=np.array([np.mean(a[i::n]) for i in range(n)])
        score=(max(means)-np.mean(means))/(mean+1e-9) / (1+.035*n)
        # A doubled bar has two equally strong phase means. A unique bar
        # accent should exceed the second strongest phase as well as the mean.
        score += .45*(np.max(means)-np.partition(means,-2)[-2])/(mean+1e-9)
        ranked.append((float(score),n,int(np.argmax(means))))
    ranked.sort(reverse=True)
    score,n,phase=ranked[0]
    alternatives={2:['2/4','6/8'],3:['3/4','9/8'],4:['4/4','12/8'],5:['5/4'],7:['7/8']}[n]
    if score < .22:
        return None,None,[],alternatives,'Low','Accent periodicity is weak; meter and downbeats are undetermined.'
    # Grouping cannot establish denominator or distinguish compound notation.
    downbeats=[round(float(x),3) for x in beats[phase::n]]
    # Compare recurrent inner attacks at halves and thirds of each pulse.
    def strength(fraction):
        samples=[]
        for t,period in zip(beats,np.diff(beats)):
            j=int((t+period*fraction)*sr)
            onset=y[max(0,j-int(.015*sr)):j+int(.045*sr)]
            if len(onset): samples.append(np.sqrt(np.mean(onset**2)))
        return float(np.median(samples)) if samples else 0
    binary=strength(.5)
    ternary=min(strength(1/3),strength(2/3))
    if score>.28 and score-ranked[1][0]>.035 and max(binary,ternary)>.055*mean:
        if binary>2*ternary or ternary>2*binary and n in (2,3,4):
            compound=ternary>binary
            name=f'{3*n}/8' if compound else ('7/8' if n==7 else f'{n}/4')
            return name,n,downbeats,[m for m in alternatives if m!=name],'Moderate','Recurring bar accents and subdivisions favor this notation. Other written note values are possible.'
    return None,n,downbeats,alternatives,'Low','Accent pattern suggests a grouping, but audio alone does not establish the notated denominator or compound meter; downbeats are tentative.'
