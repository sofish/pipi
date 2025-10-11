# Conversational AI Optimization for Siri-like Experience

## Problem Statement

**Goal**: Achieve Siri-like conversational response times (<500ms ideal, <1s acceptable)

**Current Challenge**:
- Qwen2.5-3B on Jetson Orin Nano: **~1.5-2s** Time-to-First-Token (TTFT)
- Total pipeline: **~2.7s** (too slow for natural conversation)
- User expectation: Human-like response time (**~200-500ms**)

## User Experience Research (2025)

```
Conversational AI Latency Standards:
┌────────────────────────────────────────────────┐
│ 200-500ms:  ✓ Ideal (natural conversation)    │
│ 500ms-1s:   ⚠️ Acceptable (slight delay)       │
│ 1s-2s:      ❌ Poor (stilted, unnatural)        │
│ >2s:        ❌❌ Very Poor (40% higher hang-ups) │
├────────────────────────────────────────────────┤
│ Human baseline: 208ms average response time    │
└────────────────────────────────────────────────┘
```

**Key Insights:**
- Delays >500ms trigger listener anxiety and frustration
- Contact centers report 40% more hang-ups when response >1s
- Siri/Alexa optimize for <300ms perceived latency

---

## Current Architecture Analysis

### Pipeline Breakdown (Qwen2.5-3B INT4)

```
User: "hey pipi, 现在有点热"

┌─────────────────────────────────────────────────────────┐
│ 1. Wake Word Detection:           50-100ms              │
├─────────────────────────────────────────────────────────┤
│ 2. Speech Recognition (WhisperTRT): 450ms              │
├─────────────────────────────────────────────────────────┤
│ 3. LLM Inference (Qwen2.5-3B):   ~1500ms ⚠️ BOTTLENECK│
│    - Time to First Token (TTFT):  ~1500ms              │
│    - Token generation (20 tokens): ~400ms              │
│    Total: ~1900ms                                       │
├─────────────────────────────────────────────────────────┤
│ 4. Text-to-Speech (Piper):        600ms                │
├─────────────────────────────────────────────────────────┤
│ TOTAL LATENCY:                    ~3000ms ❌            │
└─────────────────────────────────────────────────────────┘
```

**Benchmarks** (Jetson Orin Nano Super):
- Qwen2.5-7B: 21.75 tokens/sec (INT4)
- Qwen2.5-3B: ~40-50 tokens/sec (estimated, INT4)
- **TTFT** is the killer: 1-2 seconds before ANY response

---

## Recommended Solutions

### **Solution 1: Three-Tier Intent Processing** ⭐ RECOMMENDED

Route queries intelligently based on complexity:

```
┌─────────────────────────────────────────────────────────────────┐
│ TIER 1: Fast Intent Classifier (90% of queries)                 │
├─────────────────────────────────────────────────────────────────┤
│ Technology: DistilBERT-based classifier (~80MB, CPU)            │
│ Latency: ~50ms                                                  │
│ Confidence threshold: >90%                                      │
│                                                                  │
│ Example:                                                         │
│   Input: "现在有点热"                                            │
│   Output: {                                                     │
│     intent: "climate_control",                                  │
│     confidence: 0.97,                                           │
│     action: "cool_down"                                         │
│   }                                                              │
│                                                                  │
│ Action: Template-based response (no LLM!)                       │
│   → Execute climate_control.cool_down()                         │
│   → "好的,我已经把空调温度调低了"                                │
│                                                                  │
│ Total Pipeline:                                                 │
│   Wake(50ms) + ASR(450ms) + Classifier(50ms) + TTS(600ms)      │
│   = 1150ms ✓ Acceptable for simple commands                    │
├─────────────────────────────────────────────────────────────────┤
│ TIER 2: Local LLM - Qwen2.5-0.5B (8% of queries)              │
├─────────────────────────────────────────────────────────────────┤
│ Technology: TensorRT-LLM + Qwen2.5-0.5B-Instruct (INT4)        │
│ VRAM: ~500MB (vs 4GB for 3B)                                    │
│ Speed: ~150-200 tokens/sec (4-5x faster than 3B)                │
│ TTFT: ~200-400ms (estimated)                                    │
│ Confidence threshold: 70-90%                                    │
│                                                                  │
│ Example:                                                         │
│   Input: "帮我规划一下今天的任务"                                │
│   Classifier confidence: 75% (ambiguous)                        │
│   → Route to Qwen2.5-0.5B                                       │
│                                                                  │
│ Total Pipeline:                                                 │
│   Wake(50ms) + ASR(450ms) + LLM(400ms) + TTS(600ms)            │
│   = 1500ms ⚠️ Borderline but acceptable                        │
├─────────────────────────────────────────────────────────────────┤
│ TIER 3: Remote API - DeepSeek (2% of queries)                  │
├─────────────────────────────────────────────────────────────────┤
│ Technology: DeepSeek API (cloud)                                │
│ Latency: 2-3s                                                   │
│ Confidence threshold: <70%                                      │
│                                                                  │
│ Example:                                                         │
│   Input: "如果明天下雨的话，你觉得我应该带伞吗？还要考虑我        │
│            下午有个重要会议,不能淋湿"                             │
│   Classifier confidence: 45% (very complex)                     │
│   → Route to DeepSeek API                                       │
│                                                                  │
│ User Expectation: Complex query = acceptable wait               │
│ Total: ~2500ms (acceptable for obviously complex questions)     │
└─────────────────────────────────────────────────────────────────┘
```

#### Routing Logic Implementation

```python
class ConversationalPipeline:
    def __init__(self):
        self.intent_classifier = load_distilbert_classifier()  # CPU, 80MB
        self.local_llm = load_qwen_0_5b()  # GPU, 500MB
        self.remote_api = DeepSeekAPI()

        # Predefined intents with templates
        self.intents = {
            "climate_control": {
                "cool_down": "好的,我已经把空调温度调低了",
                "warm_up": "好的,我已经把空调温度调高了",
            },
            "person_following": {
                "start": "好的,我会跟着你,运动时长{duration}分钟",
            },
            "greeting": {
                "hello": "你好!有什么可以帮你的吗?",
                "goodbye": "再见!祝你有美好的一天!",
            },
            "status_query": {
                "battery": "当前电量{battery}%",
                "location": "我现在在{location}",
            }
        }

    async def process(self, transcript: str):
        # Tier 1: Fast classifier (50ms)
        result = self.intent_classifier.predict(transcript)

        if result.confidence > 0.90:
            # Template-based response (instant)
            return self.execute_intent_template(
                result.intent,
                result.entities
            )

        elif result.confidence > 0.70:
            # Tier 2: Local LLM with streaming (400ms TTFT)
            async for token in self.local_llm.stream(transcript):
                yield token  # Start TTS immediately!

        else:
            # Tier 3: Remote API (2-3s)
            # Show "thinking" indicator to user
            return await self.remote_api.generate(transcript)
```

#### Intent Classifier Training

```yaml
Training Data:
  climate_control:
    - "现在有点热"
    - "太冷了"
    - "开空调"
    - "调高温度"
    - variations: ~100 samples per intent

  person_following:
    - "陪我运动"
    - "跟着我走"
    - "follow me"
    - variations: ~100 samples

  greeting:
    - "你好"
    - "hey pipi"
    - "早上好"
    - variations: ~50 samples

Model: DistilBERT-base-chinese (fine-tuned)
Accuracy: >95% on validation set
Size: 80MB
Inference: 50ms on CPU (Jetson Orin)
```

---

### **Solution 2: Use Qwen2.5-0.5B Only** (Simpler alternative)

Replace Qwen2.5-3B with 0.5B for ALL local inference:

```
Advantages:
  ✓ 4-5x faster inference (~150-200 tokens/sec)
  ✓ TTFT: ~200-400ms (vs 1500ms for 3B)
  ✓ Memory: 500MB vs 4GB (frees GPU for vision)
  ✓ Can run alongside perception models
  ✓ "Well-suited for edge-side applications" (Alibaba)

Disadvantages:
  ✗ Less capable reasoning (0.5B vs 3B parameters)
  ✗ May struggle with complex queries
  ✗ Lower accuracy for nuanced intent parsing

Total Pipeline with 0.5B only:
  Wake(50ms) + ASR(450ms) + LLM(400ms) + TTS(600ms)
  = ~1500ms (borderline acceptable)
```

**When to use**: If you want simplicity and can tolerate slightly lower quality for complex queries.

---

### **Solution 3: Streaming + Perceived Latency** (Complement to above)

Even with fast models, use **streaming inference** to improve perceived speed:

```
Traditional (Bad UX):
User: "现在有点热"
[2 second silence...]
Robot: "好的,我已经把空调温度调低了"

Streaming (Better UX):
User: "现在有点热"
[300ms]
Robot: "好的" ← START speaking while LLM still generating!
[+200ms]
"我已经"
[+200ms]
"把空调"
[+200ms]
"温度调低了"

Total time: Still ~1.9s, but FEELS much faster!
```

**Implementation with TensorRT-LLM:**

```python
async def streaming_response(transcript: str):
    # Start LLM generation
    token_stream = llm.generate_stream(transcript)

    # Buffer first few tokens before starting TTS
    buffer = []
    async for token in token_stream:
        buffer.append(token)

        if len(buffer) >= 3:  # Start TTS after 3 tokens
            # Start TTS on buffered tokens
            tts.speak_async(" ".join(buffer))
            buffer = []

            # Continue streaming remaining tokens to TTS
            async for remaining_token in token_stream:
                tts.speak_async(remaining_token)
            break
```

**Benefits:**
- User hears response start in ~300-500ms
- Perceived latency reduced by 50-70%
- Better for longer responses

---

## Performance Comparison Table

| Solution | Latency (Simple) | Latency (Complex) | GPU Memory | Quality | Complexity |
|----------|------------------|-------------------|------------|---------|------------|
| **Original (Qwen2.5-3B)** | ~2.7s ❌ | ~2.7s | 4GB | High | Low |
| **Tier 1+2+3 (RECOMMENDED)** | ~1.15s ✓ | ~1.5s / 2.5s | 500MB | High | Medium |
| **Qwen2.5-0.5B only** | ~1.5s ⚠️ | ~1.5s | 500MB | Medium | Low |
| **3B + Streaming** | ~1.2s ⚠️ | ~1.5s | 4GB | High | Medium |

**Legend:**
- ✓ Good (<1.2s)
- ⚠️ Borderline (1.2-1.8s)
- ❌ Poor (>2s)

---

## Recommended Implementation Plan

### Phase 1: Quick Win (Week 1)
1. **Replace Qwen2.5-3B with Qwen2.5-0.5B**
   - Immediate 4x speedup
   - Test response quality
   - Measure real-world TTFT

2. **Enable streaming inference**
   - Integrate TensorRT-LLM streaming API
   - Pipe tokens to TTS as generated
   - Measure perceived latency improvement

**Expected Result**: Latency drops from 2.7s → 1.5s

### Phase 2: Optimize (Week 2-3)
3. **Build intent classifier**
   - Collect ~500 training samples (common queries)
   - Fine-tune DistilBERT-base-chinese
   - Target: >95% accuracy on top 10 intents

4. **Implement three-tier routing**
   - Tier 1: Classifier + templates (>90% confidence)
   - Tier 2: Qwen2.5-0.5B (70-90% confidence)
   - Tier 3: DeepSeek API (<70% confidence)

**Expected Result**: 90% queries <1.2s, 8% <1.5s, 2% <3s

### Phase 3: Measure & Tune (Week 4)
5. **Real-world testing**
   - Record 100 conversations
   - Measure latency distribution
   - Identify misrouted queries

6. **Tune thresholds**
   - Adjust confidence thresholds
   - Add more intents based on usage
   - Retrain classifier if needed

---

## Alternative Models to Consider

If Qwen2.5-0.5B quality is insufficient:

| Model | Size | Speed (est.) | Quality | Notes |
|-------|------|--------------|---------|-------|
| **Qwen2.5-1.5B** | 1.5B | ~80-100 tok/s | Better | 2x slower than 0.5B, 2x faster than 3B |
| **Phi-3.5-mini** | 3.8B | ~35-45 tok/s | High | Similar to 3B, slightly faster |
| **Gemma-2-2B** | 2B | ~60-80 tok/s | Medium | Good balance |

**Recommendation**: Start with **Qwen2.5-0.5B**, upgrade to 1.5B only if quality issues arise.

---

## Metrics to Track

```yaml
Performance Metrics:
  - p50_latency: <1.2s (50th percentile)
  - p95_latency: <2.0s (95th percentile)
  - ttft_avg: <500ms (time to first token)

Quality Metrics:
  - intent_accuracy: >95% (Tier 1 classifier)
  - user_satisfaction: >90% (post-interaction survey)
  - retry_rate: <5% (user asks to repeat/clarify)

Resource Metrics:
  - gpu_memory: <1GB (for LLM)
  - cpu_usage: <40% (Tier 1 classifier)
  - response_timeout: 0% (no queries >5s)
```

---

## Conclusion

**Your original plan (Qwen2.5-3B) is too slow for Siri-like conversation.**

**Recommended approach:**
1. ✅ **Use three-tier routing** (classifier + 0.5B + API)
2. ✅ **Start with Qwen2.5-0.5B** (not 3B)
3. ✅ **Enable streaming inference**
4. ✅ **Measure and iterate**

This gives you:
- **Fast path** (<1.2s for 90% of queries)
- **Quality** (complex queries still get proper LLM)
- **Memory efficiency** (500MB vs 4GB)
- **Scalability** (add intents without retraining)

**Next step**: Prototype with Qwen2.5-0.5B and measure real TTFT on Jetson Orin Nano Super!

---

## References

- [ElevenLabs: Optimizing Conversational AI Latency](https://elevenlabs.io/blog/how-do-you-optimize-latency-for-conversational-ai)
- [Human Conversation Response Time: 208ms average](https://www.retellai.com/blog/why-low-latency-matters-how-retell-ai-outpaces-traditional-players)
- [TensorRT-LLM Benchmarking](https://developer.nvidia.com/blog/llm-inference-benchmarking-performance-tuning-with-tensorrt-llm/)
- [Qwen2.5 Edge Device Performance](https://arxiv.org/html/2504.17376v1)

