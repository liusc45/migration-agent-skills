# Pattern Examples

Short sketches. They show structure, not production code; adapt names and error types to the project.

## Newtype (Rust)

Before (Python): order IDs, user IDs and amounts are all `int`, and a mix-up is only found at runtime.

```rust
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct UserId(u64);

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct OrderId(u64);

pub fn load_order(user: UserId, order: OrderId) -> Result<Order, NotFound> { /* ... */ }
// load_order(order_id, user_id) no longer compiles.
```

## Typestate (Rust)

Before (Java): `connection.send(msg)` throws if `connect()` was not called.

```rust
use std::marker::PhantomData;

pub struct Disconnected;
pub struct Connected;

pub struct Conn<S> { /* socket ... */ _state: PhantomData<S> }

impl Conn<Disconnected> {
    pub fn connect(self) -> Result<Conn<Connected>, ConnError> { /* ... */ }
}

impl Conn<Connected> {
    pub fn send(&mut self, msg: &[u8]) -> Result<(), ConnError> { /* ... */ }
    pub fn close(self) -> Conn<Disconnected> { /* ... */ }
}
```

`send` only exists on `Conn<Connected>`, so sending before connecting is a compile error.

## Extension trait instead of monkey patching (Rust)

Before (Ruby): `class String; def slug; ...; end; end`

```rust
pub trait SlugExt {
    fn slug(&self) -> String;
}

impl SlugExt for str {
    fn slug(&self) -> String {
        self.trim().to_lowercase().split_whitespace().collect::<Vec<_>>().join("-")
    }
}
```

## Functional Options (Go)

Before (Python): `Server(host, port=8080, timeout=None, tls=False)`

```go
type Option func(*Server)

func WithPort(p int) Option          { return func(s *Server) { s.port = p } }
func WithTimeout(d time.Duration) Option { return func(s *Server) { s.timeout = d } }

func NewServer(host string, opts ...Option) *Server {
    s := &Server{host: host, port: 8080, timeout: 30 * time.Second}
    for _, o := range opts {
        o(s)
    }
    return s
}
```

## Worker pool with context (Go)

```go
func RunPool(ctx context.Context, workers int, jobs <-chan Job) <-chan Result {
    out := make(chan Result)
    var wg sync.WaitGroup
    for i := 0; i < workers; i++ {
        wg.Add(1)
        go func() {
            defer wg.Done()
            for {
                select {
                case <-ctx.Done():
                    return
                case j, ok := <-jobs:
                    if !ok {
                        return
                    }
                    select {
                    case out <- process(ctx, j):
                    case <-ctx.Done():
                        return
                    }
                }
            }
        }()
    }
    go func() { wg.Wait(); close(out) }()
    return out
}
```

## Worked redesign: OOP hierarchy → Rust / Go

Source (Python), simplified:

```python
class Notifier:
    def send(self, user, msg): raise NotImplementedError

class EmailNotifier(Notifier):
    def send(self, user, msg): smtp.send(user.email, msg)

class SmsNotifier(Notifier):
    def send(self, user, msg): sms.send(user.phone, msg)

registry = {}  # module-level mutable singleton
def register(name, n): registry[name] = n
```

Rust redesign:

- `Notifier` hierarchy → `trait Notifier { fn send(&self, user: &User, msg: &str) -> Result<(), NotifyError>; }`.
- Runtime selection → `HashMap<String, Box<dyn Notifier>>` owned by the application state, built in `main` and passed by reference (no global registry).
- Failures → `NotifyError` enum instead of exceptions.

Go redesign:

- `type Notifier interface { Send(ctx context.Context, u User, msg string) error }`.
- Registry → `map[string]Notifier` field on an `App` struct created in `main`.
- Cancellation and timeouts via `ctx`.

ADR sketch:

```markdown
## ADR-00N: Replace Notifier class hierarchy and global registry
- Context: Python base class + subclasses, module-level registry mutated at import time.
- Decision: trait/interface per channel; registry owned by application state and injected.
- Alternatives rejected: global lazy registry (hidden shared state, hard to test); enum dispatch (channels come from plugins at runtime).
- Parity check: same channels, same recipient selection, same error mapping for unknown channel.
```
