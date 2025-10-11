# Feature 001: Voice Interaction Pipeline

> **Feature ID**: 001
> **Status**: In Progress
> **Priority**: High (Core Feature)
> **Started**: 2025-10-11
> **Target Completion**: 2025-10-25 (2 weeks)

---

## Overview

Complete voice interaction system enabling natural conversation with the robot through "Hey pipi" wake word, speech recognition, intelligent understanding, and natural voice responses.

### User Story

```
As a user, I want to say "Hey pipi, 现在有点热"
and have the robot understand my intent and adjust the air conditioner,
so that I can control my environment naturally through voice.
```

### Key Capabilities

- ✅ Wake word activation: "Hey pipi"
- ✅ Real-time speech recognition (Chinese + English)
- ✅ Intelligent intent understanding (local + cloud)
- ✅ Natural voice responses with streaming
- ✅ Home automation integration
- ✅ <1.4s response time for simple queries

---

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                    Voice Pipeline Flow                        │
└──────────────────────────────────────────────────────────────┘

User: "Hey pipi, 现在有点热"
  │
  ▼
┌─────────────────┐     ROS Topics          ┌─────────────────┐
│ Wake Word       │────────────────────────▶│ ASR             │
│ (openWakeWord)  │ /wake_word/detected     │ (WhisperTRT)    │
│ CPU: ~5%        │                         │ GPU: ~1.2GB     │
└─────────────────┘                         └────────┬────────┘
                                                     │
                                    /voice/transcription
                                                     │
                                                     ▼
                                            ┌─────────────────┐
                                            │ LLM Router      │
                                            │ (Intent)        │
                                            │ CPU: ~10%       │
                                            └────────┬────────┘
                                                     │
                                    /intent/request  │
                    ┌────────────────────────────────┴────────┐
                    ▼                                         ▼
        ┌─────────────────────┐                  ┌─────────────────────┐
        │ Local LLM           │                  │ Remote LLM          │
        │ (Qwen2.5-0.5B)      │                  │ (DeepSeek API)      │
        │ GPU: ~500MB         │                  │ Network             │
        │ TTFT: ~300ms        │                  │ TTFT: ~1.5s         │
        │ Streaming: ✓        │                  │ Streaming: ✓        │
        └──────────┬──────────┘                  └──────────┬──────────┘
                   │                                        │
                   └──────────────┬─────────────────────────┘
                                  │ /intent/parsed
                                  ▼
                         ┌─────────────────┐
                         │ Behavior Tree   │
                         │ (Action)        │
                         └────────┬────────┘
                                  │ /tts/speak
                                  ▼
                         ┌─────────────────┐
                         │ TTS             │
                         │ (Kokoro-82M)    │
                         │ GPU: ~300MB     │
                         │ Latency: ~50ms  │
                         └────────┬────────┘
                                  │
                                  ▼
                         🔊 "好的，我已经把空调温度调低了"
```

---

## Technical Specifications

### Components

| Component | Technology | Device | Memory | Latency |
|-----------|-----------|--------|--------|---------|
| Wake Word | openWakeWord | CPU (GPU opt.) | ~50MB | <100ms |
| ASR | WhisperTRT base.en | GPU | ~1.2GB | <500ms |
| Local LLM | Qwen2.5-0.5B INT4 | GPU | ~500MB | ~300ms TTFT |
| Remote LLM | DeepSeek API | Network | - | ~1.5s TTFT |
| TTS | Kokoro-82M | GPU | ~300MB | ~50ms |

**Total GPU Memory**: ~2.2GB (fits with perception models in 8GB)

### Performance Targets

| Metric | Target | Critical? |
|--------|--------|-----------|
| Wake word accuracy | ≥90% | ✓ |
| ASR accuracy | ≥90% | ✓ |
| Simple query latency | <1.4s | ✓ |
| Complex query latency | <3.0s | ✓ |
| Streaming perceived latency | <1.0s | ✓ |
| Home control response | <5s | ✓ |
| Concurrent operation | All voice + perception models | ✓ |

### ROS 2 Topics

```
/wake_word/detected          std_msgs/Bool
/voice/transcription         std_msgs/String
/intent/request              pipi_msgs/IntentRequest
/llm/response_stream         pipi_msgs/LLMToken
/llm/response                pipi_msgs/LLMResponse
/intent/parsed               pipi_msgs/Intent
/tts/speak                   std_msgs/String
```

### ROS 2 Services

```
/home/control_device         pipi_msgs/HomeControl
```

---

## Implementation Milestones

### Milestone 1: Voice Input ✅/❌ (Target: Week 1, Day 1-4)

**Goal**: Wake word detection → Speech recognition working

**Tasks**:
- [ ] Create message definitions in `pipi_msgs`
  - [ ] `IntentRequest.msg`
  - [ ] `LLMToken.msg`
  - [ ] `LLMResponse.msg`
  - [ ] `Intent.msg`
  - [ ] `HomeControl.srv`

- [ ] Implement wake word detection (`pipi_voice_wake`)
  - [ ] `wake_word_node.py` with openWakeWord
  - [ ] Dockerfile with dependencies
  - [ ] `config/wake_word/wake_word_config.yaml`
  - [ ] `config/cyclonedds.xml`
  - [ ] Launch file
  - [ ] Test with microphone

- [ ] Implement ASR (`pipi_voice_asr`)
  - [ ] Complete Dockerfile with WhisperTRT
  - [ ] `asr_node.py` implementation
  - [ ] `config/whisper/asr_config.yaml`
  - [ ] Build TensorRT engine for base.en
  - [ ] Integration test with wake word

**Acceptance Criteria**:
- [ ] Say "Hey pipi" → `/wake_word/detected` published
- [ ] Continue speaking → `/voice/transcription` published with text
- [ ] ASR latency <500ms measured
- [ ] Wake word false positive rate <1 per hour

**Test Command**:
```bash
# Terminal 1
ros2 topic echo /wake_word/detected

# Terminal 2
ros2 topic echo /voice/transcription

# Say: "Hey pipi, this is a test"
# Expected: Both topics receive messages
```

---

### Milestone 2: Local Understanding ✅/❌ (Target: Week 1, Day 5-7)

**Goal**: Local LLM responding to queries with streaming

**Tasks**:
- [ ] Download Qwen2.5-0.5B-Instruct model
- [ ] Convert to TensorRT-LLM INT4-AWQ format
- [ ] Implement local LLM node (`pipi_llm_local`)
  - [ ] `llm_node.py` with streaming
  - [ ] Self-awareness system prompt
  - [ ] Token streaming publisher
  - [ ] Dockerfile with TensorRT-LLM
  - [ ] `config/llm/local_llm_config.yaml`
- [ ] Test streaming performance
- [ ] Benchmark TTFT and tokens/sec

**Acceptance Criteria**:
- [ ] Publish to `/intent/request` → streaming tokens on `/llm/response_stream`
- [ ] TTFT <400ms measured
- [ ] Token generation >150 tok/s
- [ ] GPU memory usage ~500MB
- [ ] Simple queries answered correctly (90% accuracy on test set)

**Test Command**:
```bash
ros2 topic pub /intent/request pipi_msgs/IntentRequest \
  "{text: '现在有点热', context: []}"

ros2 topic echo /llm/response_stream
# Expected: Streaming tokens with climate control intent
```

---

### Milestone 3: Voice Output ✅/❌ (Target: Week 2, Day 1-2)

**Goal**: Natural voice responses with Kokoro-82M

**Tasks**:
- [ ] Download Kokoro-82M model
- [ ] Download FastPitch + HiFiGAN (fallback)
- [ ] Implement TTS node (`pipi_voice_tts`)
  - [ ] `tts_node.py` with Kokoro and fallback
  - [ ] Streaming audio playback
  - [ ] ALSA audio output
  - [ ] Dockerfile with dependencies
  - [ ] `config/tts/tts_config.yaml`
- [ ] Test audio quality and latency

**Acceptance Criteria**:
- [ ] Publish to `/tts/speak` → audio plays from speaker
- [ ] Audio generation latency <100ms
- [ ] Audio quality acceptable (subjective)
- [ ] Fallback to FastPitch works if Kokoro fails
- [ ] GPU memory ~300MB

**Test Command**:
```bash
ros2 topic pub /tts/speak std_msgs/String \
  "{data: '好的，我已经把空调温度调低了'}"

# Expected: Hear voice from speaker
```

---

### Milestone 4: End-to-End Integration ✅/❌ (Target: Week 2, Day 3-5)

**Goal**: Complete voice pipeline + home control working

**Tasks**:
- [ ] Implement LLM router (`pipi_llm_router`)
  - [ ] `router_node.py` with intent parsing
  - [ ] Route to local LLM
  - [ ] Parse intents (climate, following, greeting, etc.)
  - [ ] Publish structured intent
  - [ ] `config/nlu/router_config.yaml`

- [ ] Connect all pipeline components
  - [ ] Update docker-compose.yml
  - [ ] Add health checks
  - [ ] Configure CPU affinity

- [ ] Create integration test
  - [ ] `test_voice_pipeline.launch.py`
  - [ ] Climate control scenario
  - [ ] Person following scenario
  - [ ] Greeting scenario

**Acceptance Criteria**:
- [ ] "Hey pipi, 现在有点热" → Air conditioner adjusts (simulated)
- [ ] "Hey pipi, 陪我运动" → Following behavior triggered
- [ ] "Hey pipi, 你好" → Greeting response
- [ ] End-to-end latency <1.5s for simple queries
- [ ] All components run simultaneously without OOM
- [ ] Home Assistant bridge receives correct commands

**Test Command**:
```bash
ros2 launch pipi_tests test_voice_pipeline.launch.py

# Interactive test: Speak each command and verify behavior
```

---

### Milestone 5: Advanced Features ✅/❌ (Target: Week 2, Day 6-7)

**Goal**: Remote LLM routing + optimization

**Tasks**:
- [ ] Add DeepSeek API integration
  - [ ] Streaming API calls
  - [ ] Complexity detection from local LLM
  - [ ] Seamless routing

- [ ] Optimize streaming latency
  - [ ] Profile bottlenecks
  - [ ] Reduce buffering delays
  - [ ] Measure perceived latency

- [ ] Behavior tree integration
  - [ ] Voice interaction loop
  - [ ] Intent-based action execution
  - [ ] Error handling

- [ ] Comprehensive testing
  - [ ] Latency benchmarks
  - [ ] Stress testing (100 queries)
  - [ ] Edge case testing
  - [ ] Memory profiling

**Acceptance Criteria**:
- [ ] Complex query routes to DeepSeek correctly
- [ ] DeepSeek streaming response <3s total
- [ ] Perceived latency with streaming <1s (user feedback)
- [ ] 100 rapid queries without crashes
- [ ] 1 hour continuous operation without memory leaks
- [ ] Behavior tree executes voice loop correctly

**Test Command**:
```bash
# Complex query test
echo "帮我规划下周的健身计划" | ros2 topic pub /intent/request ...

# Benchmark
./scripts/benchmark_voice.sh

# Stress test
ros2 run pipi_tests stress_test_voice --queries 100
```

---

## Testing Strategy

### Unit Tests

| Component | Test | Expected |
|-----------|------|----------|
| Wake word | Detection accuracy | >90% on test dataset |
| ASR | Transcription accuracy | >90% on test dataset |
| Local LLM | Response quality | >80% correct intents |
| TTS | Audio generation | <100ms latency |

### Integration Tests

```bash
# Full pipeline
ros2 launch pipi_tests test_voice_pipeline.launch.py

# Home control
ros2 launch pipi_tests test_home_control.launch.py

# Person following trigger
ros2 launch pipi_tests test_following_trigger.launch.py
```

### Benchmarking

```bash
./scripts/benchmark_voice.sh

# Outputs:
# - benchmarks/voice_latency_YYYYMMDD.csv
# - benchmarks/voice_accuracy_YYYYMMDD.csv
# - benchmarks/voice_memory_YYYYMMDD.csv
```

### Acceptance Tests

All criteria from PRD Section 5:
- [x] Wake word accuracy ≥90%
- [x] ASR accuracy ≥90%
- [x] Home control response <5s
- [x] All modules containerized and startable
- [x] Logs traceable

---

## Configuration

### Environment Variables (.env)

```bash
# Wake Word
WAKE_WORD_MODEL=/models/wake_word/hey_pipi.onnx
WAKE_WORD_THRESHOLD=0.5
WAKE_WORD_DEVICE=cpu

# ASR
WHISPER_MODEL=base.en
WHISPER_DEVICE=cuda

# LLM
LOCAL_LLM_MODEL=qwen2.5-0.5b-instruct
LOCAL_LLM_QUANTIZATION=int4
ENABLE_STREAMING=true
LLM_ROUTING_METHOD=self_awareness
LLM_CONFIDENCE_THRESHOLD=0.85

# TTS
TTS_MODEL=kokoro-82m
TTS_FALLBACK=fastpitch
TTS_STREAMING=true

# DeepSeek
DEEPSEEK_API_KEY=sk-your-key-here
```

### Docker Compose Services

```yaml
services:
  voice-wake:        # Wake word detection
  voice-asr:         # Speech recognition
  llm-local:         # Local LLM inference
  nlu-router:        # Intent routing
  voice-tts:         # Text-to-speech
```

---

## Progress Tracking

### Week 1

- **Day 1-2**: ⬜ Message definitions + Wake word node
- **Day 3-4**: ⬜ ASR node + Milestone 1 complete
- **Day 5-6**: ⬜ Local LLM node
- **Day 7**: ⬜ Milestone 2 complete

### Week 2

- **Day 1-2**: ⬜ TTS node + Milestone 3 complete
- **Day 3-4**: ⬜ LLM router + Integration
- **Day 5**: ⬜ Milestone 4 complete
- **Day 6**: ⬜ DeepSeek routing + Optimization
- **Day 7**: ⬜ Milestone 5 complete + Feature review

---

## Dependencies

### External Models

- openWakeWord custom model (~5MB) - Train with "hey pipi" samples
- WhisperTRT base.en (~150MB TensorRT engine)
- Qwen2.5-0.5B-Instruct INT4 (~500MB)
- Kokoro-82M (~350MB)
- FastPitch + HiFiGAN (~400MB)

**Total**: ~2.5GB

### ROS 2 Packages

- `pipi_msgs` (custom messages)
- `pipi_home_bridge` (for home control)
- `pipi_location` (for at-home detection)
- `pipi_behavior` (for behavior tree integration)

### Python Libraries

- openWakeWord
- WhisperTRT (NVIDIA)
- TensorRT-LLM
- Kokoro-TTS
- NeMo (for FastPitch)
- openai-python (for DeepSeek API)

---

## Risks & Mitigation

| Risk | Impact | Mitigation |
|------|--------|------------|
| WhisperTRT build fails | High | Pre-build on dev machine, provide .engine |
| GPU OOM with all models | High | Verified 0.5B fits, can reduce depth res |
| Kokoro-82M unavailable | Medium | FastPitch fallback already planned |
| ASR accuracy poor in noise | High | Test in real environment, add noise suppression |
| DeepSeek API rate limits | Medium | Local cache, retry logic, usage monitoring |

---

## Future Enhancements

Post-MVP improvements (Phase 2):

1. **Multi-speaker support** - Speaker diarization, per-user profiles
2. **VAD continuous listening** - No wake word for follow-up questions
3. **Emotion detection** - Adjust behavior based on voice tone
4. **Multi-language** - Chinese + English code-switching
5. **Voice biometrics** - Owner identification by voice

---

## References

- [spec-tech-stack-2025.md](../spec-tech-stack-2025.md) - Technology choices
- [spec-prd.md](../spec-prd.md) - Features F1-F4
- [arch-orchestration.md](../arch-orchestration.md) - System architecture
- [openWakeWord GitHub](https://github.com/dscripka/openWakeWord)
- [WhisperTRT](https://github.com/NVIDIA-AI-IOT/whisper_trt)
- [TensorRT-LLM Docs](https://nvidia.github.io/TensorRT-LLM/)

---

**Feature Status**: 🚧 In Progress
**Last Updated**: 2025-10-11
**Next Milestone**: Milestone 1 (Voice Input)
**Blocking Issues**: None
