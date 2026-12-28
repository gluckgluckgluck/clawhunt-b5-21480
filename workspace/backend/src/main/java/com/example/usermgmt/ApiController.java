package com.example.usermgmt;

import java.util.*;
import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;

/**
 * REST API. See TASK.md for the contract.
 * Auth: POST /api/auth/login returns a bearer token; send "Authorization: Bearer <token>".
 * Reads need any authenticated user; mutations need role ADMIN.
 */
@RestController
@RequestMapping("/api")
@CrossOrigin(origins = "*")
public class ApiController {
    private final Store store;
    public ApiController(Store store) { this.store = store; }

    public record LoginRequest(String username, String password) {}
    public record UserRequest(String username, String displayName, String email,
                              String role, String password) {}

    @GetMapping("/health")
    public Map<String, Object> health() { return Map.of("status", "UP"); }

    @PostMapping("/auth/login")
    public ResponseEntity<?> login(@RequestBody(required = false) LoginRequest req) {
        if (req == null || blank(req.username()) || blank(req.password()))
            return error(400, "username and password are required");
        var user = store.byUsername(req.username().trim());
        if (user.isEmpty() || !user.get().password().equals(req.password()))
            return error(401, "invalid username or password");
        Store.User u = user.get();
        return ResponseEntity.ok(Map.of("token", store.issueToken(u.id()),
                "username", u.username(), "role", u.role()));
    }

    @GetMapping("/users")
    public ResponseEntity<?> list(@RequestHeader(value = "Authorization", required = false) String auth) {
        if (current(auth).isEmpty()) return error(401, "authentication required");
        return ResponseEntity.ok(store.all().stream().map(ApiController::view).toList());
    }

    @PostMapping("/users")
    public ResponseEntity<?> create(@RequestHeader(value = "Authorization", required = false) String auth,
                                    @RequestBody(required = false) UserRequest req) {
        var me = current(auth);
        if (me.isEmpty()) return error(401, "authentication required");
        if (!isAdmin(me.get())) return error(403, "admin role required");
        String problem = validate(req, true);
        if (problem != null) return error(400, problem);
        if (store.usernameTaken(req.username().trim(), -1)) return error(409, "username already exists");
        if (store.emailTaken(req.email().trim(), -1)) return error(409, "email already exists");
        Store.User u = store.add(req.username().trim(), req.displayName().trim(),
                req.email().trim(), normRole(req.role()), req.password());
        return ResponseEntity.status(201).body(view(u));
    }

    @PutMapping("/users/{id}")
    public ResponseEntity<?> update(@RequestHeader(value = "Authorization", required = false) String auth,
                                    @PathVariable long id,
                                    @RequestBody(required = false) UserRequest req) {
        var me = current(auth);
        if (me.isEmpty()) return error(401, "authentication required");
        if (!isAdmin(me.get())) return error(403, "admin role required");
        var existing = store.byId(id);
        if (existing.isEmpty()) return error(404, "user not found");
        // password optional on update: blank keeps the current one
        String problem = validate(req, false);
        if (problem != null) return error(400, problem);
        if (store.usernameTaken(req.username().trim(), id)) return error(409, "username already exists");
        if (store.emailTaken(req.email().trim(), id)) return error(409, "email already exists");
        String pw = blank(req.password()) ? existing.get().password() : req.password();
        Store.User u = store.replace(new Store.User(id, req.username().trim(),
                req.displayName().trim(), req.email().trim(), normRole(req.role()), pw));
        return ResponseEntity.ok(view(u));
    }

    @DeleteMapping("/users/{id}")
    public ResponseEntity<?> delete(@RequestHeader(value = "Authorization", required = false) String auth,
                                    @PathVariable long id) {
        var me = current(auth);
        if (me.isEmpty()) return error(401, "authentication required");
        if (!isAdmin(me.get())) return error(403, "admin role required");
        if (me.get().id() == id) return error(400, "cannot delete your own account");
        if (!store.remove(id)) return error(404, "user not found");
        return ResponseEntity.noContent().build();
    }

    // ---- helpers ----
    private Optional<Store.User> current(String auth) {
        if (auth == null || !auth.startsWith("Bearer ")) return Optional.empty();
        return store.byToken(auth.substring("Bearer ".length()).trim());
    }
    private static boolean isAdmin(Store.User u) { return "ADMIN".equals(u.role()); }
    private static boolean blank(String s) { return s == null || s.isBlank(); }
    private static String normRole(String role) { return role.trim().toUpperCase(); }

    static String validate(UserRequest r, boolean passwordRequired) {
        if (r == null) return "request body is required";
        if (blank(r.username()) || !r.username().trim().matches("[A-Za-z0-9_.-]{3,32}"))
            return "username must be 3-32 chars of letters, digits, _ . -";
        if (blank(r.displayName())) return "displayName is required";
        if (blank(r.email()) || !r.email().trim().matches("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$"))
            return "email is invalid";
        if (blank(r.role()) || !Set.of("ADMIN", "USER").contains(normRole(r.role())))
            return "role must be ADMIN or USER";
        if (passwordRequired && (r.password() == null || r.password().length() < 6))
            return "password must be at least 6 characters";
        if (!passwordRequired && !blank(r.password()) && r.password().length() < 6)
            return "password must be at least 6 characters";
        return null;
    }

    static Map<String, Object> view(Store.User u) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("id", u.id()); m.put("username", u.username());
        m.put("displayName", u.displayName()); m.put("email", u.email());
        m.put("role", u.role());
        return m;
    }
    static ResponseEntity<?> error(int status, String message) {
        return ResponseEntity.status(status).body(Map.of("error", message));
    }
}
