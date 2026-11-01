> **CONFIDENTIAL. Draft for patent counsel. Do not disclose before filing.**
> Machine-assisted draft, not legal advice. It has not been through a prior-art search. Counsel should decide inventorship, because inventors must be natural persons.

# Addendum: closed-loop control of a device-task instrument

## Status: nothing here has been built or tested

This addendum proposes a different direction from `provisional_patent_concord.md`, because the frozen benchmark (proposal §22) found that the reconciled index does not beat a simple average of the ratings. A claim that rests on a better score is therefore weak. These claims rest instead on how a device controls a measurement instrument.

Everything below is **prophetic**. No device was built, and no timing, sensor or task results exist. The examples are written in the present or future tense on purpose, and must not be reworded to imply that results were obtained. The public files used in this project hold only summary task scores, with no trial-level data, so they can neither support nor refute the technical effects.

**Open questions for counsel and engineering:**
- Does this survive a professional prior-art search? Adaptive testing (for example staircase and CAT methods), sensor calibration and eye-tracker sampling control are well known. The new element, if any, is the combination in the claims. Art in adaptive cognitive testing and in digital ADHD assessment needs specific attention.
- Is it eligible? The claims are aimed at a specific control of device hardware, in line with the eligibility concerns noted in proposal §9. In India, Sections 3(i) and 3(k) need separate review.
- Are the technical effects real? They must be measured on a prototype before they are asserted as results.
- Does it require regulatory review? A device used in assessing children may be regulated.

## Summary

A portable device runs a timed task while a reconciliation processor holds a running estimate from informant reports. A controller uses that estimate and the disagreement between the informants to control the instrument itself: which stimuli are shown, at what timing, which sensors run and at what rate, and when the task stops. Timing data are corrected for the device's measured latency before they enter the estimate. The aim is to collect only as much sensor data as the decision needs.

## Proposed technical effects (to be measured, none shown)

- Fewer task trials and shorter on-screen time for the same decision certainty.
- Fewer sensor samples and less processing and energy use, because high-rate sensing runs only in trials selected by the controller.
- Response-time data comparable across devices, through per-session latency calibration.
- Less data leaving the device, because raw sensor streams are processed and discarded on the device.

## Example embodiments (prophetic)

**Example 1: tablet go/no-go task.** Before the task, the device displays a calibration pattern and measures touch-to-event latency by repeated timed prompts, storing a per-session correction. The controller sets inter-stimulus intervals and no-go proportion for each block, based on the expected reduction in uncertainty about the decision variable. If parent and teacher reports disagree on attention, the controller selects blocks with longer, sustained-attention timing. It stops the task when the decision state stops being able to change given the remaining trials.

**Example 2: sensor gating.** A front camera used for gaze estimation stays off by default. The controller turns it on, at a set frame rate, only for trials where the expected information from gaze exceeds a threshold per unit of estimated energy. Frames are processed on the device and discarded after a gaze feature is computed.

**Example 3: quality gating.** The device monitors touch sampling, frame drops and device motion. If measured timing error exceeds a limit, the controller discards the block, repeats it or reports that the task result is not usable, so a hardware problem is not read as a child's slow responses.

## Draft claims

**A1.** A portable assessment device comprising: a display; a touch sensor; at least one further sensor; a memory storing parameters that relate scale scores of a plurality of informants and task measures to a decision variable; and a processor configured to:

(a) receive scale scores from at least one informant and compute a current estimate of the decision variable and a measure of disagreement between informants;

(b) measure a timing latency of the display and touch sensor in a calibration routine and store a correction;

(c) present task stimuli on the display under control of a stimulus schedule;

(d) for each of a plurality of task blocks, select at least one of a stimulus timing, a stimulus type and an operating state of the further sensor, as a function of the current estimate, the measure of disagreement and an expected reduction in uncertainty about the decision variable;

(e) correct recorded response times using the stored correction, and update the current estimate from the corrected response times; and

(f) end the presentation of task stimuli when a decision state computed from the current estimate meets a stopping condition.

**A2.** The device of claim A1, wherein the further sensor is a camera, and the processor keeps the camera off except during task blocks for which the expected reduction in uncertainty per unit of estimated energy exceeds a threshold.

**A3.** The device of claim A2, wherein the processor derives a gaze feature on the device and discards image frames without transmitting them.

**A4.** The device of claim A1, wherein, when the measure of disagreement exceeds a threshold, the processor selects task blocks of a type associated with the construct on which the informants disagree.

**A5.** The device of claim A1, wherein the processor monitors at least one of touch sampling rate, dropped display frames and device motion during a task block, and repeats or excludes the block when a resulting timing error exceeds a limit.

**A6.** The device of claim A1, wherein the stopping condition is met when no outcome of the remaining task blocks can change the decision state.

**A7.** The device of claim A1, wherein the decision state includes a review state output when a first setting shows concern that a second setting does not.

**A8.** A method of operating a portable device, comprising the operations performed by the processor of claim A1.

**A9.** A non-transitory computer-readable medium storing instructions that cause a processor of a portable device to perform the method of claim A8.

## What would be needed to support this

1. A professional prior-art search on these claims.
2. A working prototype, and bench measurements of latency correction, sensor duty cycle and energy use. These can be done without children or gated data.
3. Any human testing would need ethics approval and suitable consent.
