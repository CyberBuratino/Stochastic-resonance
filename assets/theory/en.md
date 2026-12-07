# Stochastic resonance

Theory and guide to the demonstration

## 1 Theory

Noise often distorts sounds and images and makes weak signals hard to detect. In some nonlinear systems, noise can also help a weak signal produce a measurable response.

Stochastic resonance occurs when thermal noise of an appropriate intensity strengthens the response to a weak periodic force and brings it into step with the drive. With too little noise the system barely responds. With too much noise the signal is overwhelmed. At an intermediate intensity the system can switch regularly in time with the drive.

### Potential and driving force

Imagine a ball in one of two symmetric wells separated by a ridge. Gently rocking the wells from side to side produces a weak periodic signal. The ball rolls near the bottom of its well. Now shake the wells at random as well. Under what conditions will the ball cross the ridge in time with the rocking?

The potential energy of the particle in the absence of the driving force is

![U(x) = −ax²/2 + bx⁴/4](potential.png)

The parameter a affects the barrier height. The parameter b sets the steepness of the walls and affects the depth of the wells. For a > 0 and b > 0 the potential has two symmetric minima, the stable equilibrium positions

![x± = ±√(a/b)](minima.png)

The barrier between them is at x = 0. Its height above the bottom of each well is

![ΔU = a²/(4b)](barrier.png)

A periodic external force acts on the particle.

![F(t) = f sin(ωt)](drive.png)

Here f is the force amplitude and ω is the angular frequency. The instantaneous effective potential tilts alternately to the right and left.

![Ueff(x,t) = U(x) − xF(t)](effective.png)

As one well becomes deeper, the other becomes shallower. The static force at which one of the wells disappears is the critical force.

![Fcr = (2a/3)√(a/(3b))](critical.png)

The demonstration illustrates subthreshold driving, f < Fcr. Both wells persist throughout the cycle. In the example, a particle starting at the bottom of a well oscillates near that minimum when thermal noise is switched off.

### The Langevin equation

The surrounding medium exerts viscous drag with damping coefficient γ and random thermal impulses. The Langevin equation describes the resulting motion.

![ẍ = ax − bx³ − γẋ + F(t) + ξ](langevin.png)

Here x is the coordinate, T is the reduced temperature of the thermal bath, and ξ is white noise. The fluctuation–dissipation relation sets its intensity D = γT, with ⟨ξ(t)ξ(t + τ)⟩ = 2Dδ(τ).

### Equilibrium Boltzmann distribution

What happens if the driving force is switched off (f = 0)? The system reaches thermal equilibrium. The probability density for finding the particle at x follows the Boltzmann distribution, as can be seen from the Fokker–Planck equation.

Consider strong damping γ. The velocity relaxes rapidly, so the inertial term ẍ can be neglected. The equation of motion then reduces to a first-order equation for the coordinate.

![ẋ + (1/γ)∂U/∂x = ξ(t)/γ](overdamped.png)

For an equation of the form ẋ + ã(x) = b̃(x)ξ(t), with constant noise coefficient b̃(x) = 1/γ and ã(x) = (1/γ)∂U/∂x, the stationary Fokker–Planck equation has the following solution.

![Stationary probability density wst(x)](stationary.png)

Substituting ã(x), b̃(x) and D = γT gives the Boltzmann distribution.

![wst(x) = C̃ exp[−U(x)/T]](boltzmann.png)

C̃ normalises the density. Its two peaks are at the bottoms of the wells, x± = ±√(a/b), where the particle spends most of its time. Between them the density has a minimum at the barrier, x = 0.

### Three temperature regimes and a two-state description

The behaviour depends on the temperature T relative to the barrier height ΔU.

1. Low temperature (T ≪ ΔU). Thermal impulses rarely supply enough energy to cross the barrier. The particle spends a long time in one well and misses many cycles of the driving force.

![Low noise, T = 0.025](plot-low-noise.png)

2. Optimal intermediate temperature (stochastic resonance). The mean waiting time for a thermal transition, or Kramers time, is comparable to half the driving period, π/ω. Near the greatest tilt of the effective potential the barrier is lowest in one direction. A thermal impulse can then carry the particle across it. The switches follow the drive F(t) almost regularly.

![Resonance, T = 0.35](plot-resonance.png)

3. High temperature (T ≥ ΔU). Strong thermal noise overwhelms the weak periodic force. The particle switches frequently and irregularly between the wells and loses synchrony with the signal.

![Very high noise, T = 1.50](plot-high-noise.png)

To describe switching quantitatively, replace the continuous coordinate x(t) with a well label, for example −1 for x < 0 and +1 for x ≥ 0.

• Without a driving force (f = 0), random hops between identical wells can be approximated by a telegraph signal with Poisson switching times. The correlation with the initial state decays exponentially and the correlation time is finite.

• At resonance (f > 0 and an appropriate T), switching follows the rhythm of the sinusoidal drive. The two-state signal contains a periodic component that persists at long times. This component produces an oscillatory contribution to the correlation function with no finite decay time.

### Examples in nature and technology

• Climate. Ice ages recur on a timescale of roughly 100,000 years. A proposed explanation involving stochastic resonance helped motivate the study of the phenomenon. Small periodic changes in solar energy due to the Earth's orbit, of order 0.1% in this example, act together with faster climatic fluctuations to favour transitions between warm and glacial states.

• Biology. Wind noise can help crickets detect the weak air motion from an approaching predatory wasp. Background electrical noise can help paddlefish detect small plankton.

• Medicine and neuroscience. Background neural activity can improve sensitivity to weak stimuli. Insoles that deliver imperceptible random vibrations to the feet use this principle to improve sensory feedback and balance in older people with reduced sensation.

• Engineering. Applications include sensitive low-power detectors and image recognition in dark or foggy conditions. Controlled noise is also used in neural network training to help algorithms escape local minima.

## 2 User guide

### Plots and indicators

The Demonstration tab contains two synchronised plots and a status display.

• The status display shows whether the calculation is ready, running or paused, the current time t, the coordinate x and the number of transitions. Small fluctuations around the barrier at x = 0 do not count as separate transitions.

• The upper plot, “Particle in the potential”, shows the fixed potential U(x) as a dashed line and the instantaneous effective potential Ueff(x,t) as a solid line. The marker on the horizontal track shows the current coordinate x.

• The lower plot, “Trajectory and driving force”, shows the coordinate x(t) and the external force F(t) over time.

### Running the simulation

The buttons at the top of the left panel control the simulation.

• “Start” begins or resumes the calculation with the current parameters.

• “Pause” holds the current state and plots.

• “Stop” ends the calculation and restores the initial state at t = 0.

• “Resonance preset” starts the example with T = 0.35, a = 1.0, b = 0.5, f = 0.24, ω = 0.08 and γ = 1.0, the periodic force enabled and “Slow ×1” playback.

• “Rotate” changes the lower plot orientation. In the vertical view the coordinate aligns with the upper plot and time runs upwards. In the horizontal view time runs from left to right.

### System parameters

Use the sliders or type a value and press Enter or click outside the field. Changing a physical parameter restarts the simulation.

• “Temperature T” (0.0–1.5) sets the thermal noise intensity D = γT.

• “Barrier” (a, 0.0–2.0) and “Well depth” (b, 0.0–2.0) determine the shape of U(x). If a > 0, b must also be positive.

• “Force amplitude f” (0.0–0.5) and “Angular frequency ω” (0.02–0.2) set the periodic force F(t) = f sin(ωt).

• “Damping γ” (0.3–3.0) sets the viscous damping.

• “Periodic force” turns F(t) on or off. Switching it off disables the f and ω fields.

• “Low T” (0.025), “Medium T” (0.35) and “High T” (1.1) select three characteristic temperatures.

### Display settings

The controls at the bottom of the panel change the display while preserving the calculation.

• “Lower plot time window” shows three driving periods by default, or six if selected.

• “Color scheme” offers “By quantity” for separate coordinate and force colours, “By side of barrier” for a purple trajectory on the left of x = 0 and green on the right, and “Monochrome” for a dashed force curve.

• “Playback speed” switches between “Slow ×1” and “Fast ×15”.

### Suggested observations

1. Select “Resonance preset”. Watch how the transitions in the lower plot follow the rhythm of the sinusoidal drive F(t).

2. Select “Low T”. The particle rarely crosses the barrier even as the driving force tilts the potential.

3. Select “High T” and watch for frequent, irregular transitions that lose their relationship to the phase of the drive.

4. Clear “Periodic force”. Compare the resonant response with random thermal switching in a fixed double well U(x), the telegraph signal model.

5. With the drive off, set “Barrier” to zero (a = 0). The transition count changes to a dash because there are no longer two wells. For b > 0 the particle moves thermally in a single well. Set “Well depth” to zero as well (b = 0) to observe free Brownian motion.
