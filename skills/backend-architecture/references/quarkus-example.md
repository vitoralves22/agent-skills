# Complete Quarkus catalog slice

Each Java block is a separate source file under `src/main/java`, named after its public type. The slice adds editorial creation, lookup and listing to an example Java 21 blocking Quarkus REST application with `quarkus-rest-jackson`, `quarkus-hibernate-orm-panache`, `quarkus-hibernate-validator`, `quarkus-jdbc-postgresql`, `quarkus-flyway` and Flyway PostgreSQL support for the selected BOM. Use existing authentication to supply the `catalog-editor` role. Enable Flyway and validate the ORM schema in the sample test profile. Adapt existing schemas, error shapes, authorization and API conventions before using this in a refactor.

The example API uses 1-based pages and exact filters for optional category and status, with a title sort and a unique tie-breaker. The optional query parameters are `page`, `size`, `category`, `status` and `sort`. Enum tokens shown below are case-sensitive. A two-statement count/list read uses the datasource's isolation. Choose stronger snapshot or cursor semantics if the contract requires them.

## Schema and types

Example Flyway migration for a new isolated schema. Choose the next migration version in the target project.

```sql
create table catalog_track (
    id uuid primary key,
    title varchar(120) not null,
    category varchar(20) not null check (category in ('COURSE', 'CERTIFICATION')),
    status varchar(20) not null check (status in ('DRAFT', 'PUBLISHED'))
);
```

```java
package example.catalog.model;

public enum TrackCategory {
    COURSE, CERTIFICATION
}
```

```java
package example.catalog.model;

public enum TrackStatus {
    DRAFT, PUBLISHED
}
```

```java
package example.catalog.model;

public record TrackFilter(TrackCategory category, TrackStatus status) {
}
```

```java
package example.catalog.model;

public enum TrackOrder {
    TITLE_ASC, TITLE_DESC
}
```

```java
package example.catalog.entity;

import example.catalog.model.TrackCategory;
import example.catalog.model.TrackStatus;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import java.util.Objects;
import java.util.UUID;

@Entity
@Table(name = "catalog_track")
public class TrackEntity {
    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @Column(nullable = false, length = 120)
    private String title;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 20)
    private TrackCategory category;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 20)
    private TrackStatus status;

    protected TrackEntity() {
    }

    public TrackEntity(String title, TrackCategory category, TrackStatus status) {
        if (title.isBlank() || title.length() > 120) {
            throw new IllegalArgumentException("Track title must have 1 to 120 characters");
        }
        this.title = title;
        this.category = Objects.requireNonNull(category);
        this.status = Objects.requireNonNull(status);
    }

    public UUID id() {
        return id;
    }

    public String title() {
        return title;
    }

    public TrackCategory category() {
        return category;
    }

    public TrackStatus status() {
        return status;
    }
}
```

## Shared query and error infrastructure

```java
package example.shared.error;

public class InvalidQuery extends RuntimeException {
    public InvalidQuery(String message) {
        super(message);
    }
}
```

```java
package example.shared.error;

import jakarta.ws.rs.core.MediaType;
import jakarta.ws.rs.core.Response;
import jakarta.ws.rs.ext.ExceptionMapper;
import jakarta.ws.rs.ext.Provider;

@Provider
public class InvalidQueryMapper implements ExceptionMapper<InvalidQuery> {
    public record ErrorBody(String code, String message) {
    }

    @Override
    public Response toResponse(InvalidQuery error) {
        return Response.status(Response.Status.BAD_REQUEST)
                .type(MediaType.APPLICATION_JSON_TYPE)
                .entity(new ErrorBody("invalid_query", error.getMessage()))
                .build();
    }
}
```

```java
package example.shared.validation;

import example.shared.error.InvalidQuery;

public final class QueryValues {
    private QueryValues() {
    }

    public static int integer(String value, String parameter) {
        try {
            return Integer.parseInt(value);
        } catch (NumberFormatException failure) {
            throw new InvalidQuery(parameter + " must be an integer");
        }
    }

    public static <E extends Enum<E>> E optionalEnum(
            String value, Class<E> type, String parameter) {
        if (value == null) {
            return null;
        }
        try {
            return Enum.valueOf(type, value);
        } catch (IllegalArgumentException failure) {
            throw new InvalidQuery("Unsupported " + parameter);
        }
    }
}
```

```java
package example.shared.paging;

import example.shared.error.InvalidQuery;

public record PageRequest(int number, int size) {
    public PageRequest {
        if (number < 1 || size < 1 || size > 100 || (number - 1L) * size > 100_000) {
            throw new InvalidQuery("Use page >= 1, size from 1 to 100, offset <= 100000");
        }
    }
}
```

```java
package example.shared.paging;

import java.util.List;
import java.util.function.Function;

public record PageResult<T>(List<T> items, int page, int size, long totalItems, long totalPages) {
    public PageResult {
        items = List.copyOf(items);
    }

    public <R> PageResult<R> map(Function<T, R> mapper) {
        return new PageResult<>(items.stream().map(mapper).toList(), page, size, totalItems, totalPages);
    }
}
```

```java
package example.shared.persistence;

import example.shared.paging.PageRequest;
import example.shared.paging.PageResult;
import io.quarkus.hibernate.orm.panache.PanacheQuery;
import io.quarkus.panache.common.Page;

public final class PanachePages {
    private PanachePages() {
    }

    public static <T> PageResult<T> read(PanacheQuery<T> query, PageRequest request) {
        int size = request.size();
        long count = query.count();
        long pages = count / size + (count % size == 0 ? 0 : 1);
        var rows = query.page(Page.of(request.number() - 1, size)).list();
        return new PageResult<>(rows, request.number(), size, count, pages);
    }
}
```

The equality specification binds a typed value to a trusted, code-defined entity field. Request data never supplies identifiers. The parameter map is query infrastructure holding bound values, while the domain filter remains a record with explicit types.

```java
package example.shared.persistence;

public record EqualityFilter<T>(String field, Class<T> valueType) {
}
```

```java
package example.shared.persistence;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public final class QueryPredicates {
    private final List<String> conditions = new ArrayList<>();
    private final Map<String, Object> bindings = new LinkedHashMap<>();

    public <T> void equalIfPresent(EqualityFilter<T> filter, T value) {
        if (value != null) {
            String parameter = "value" + bindings.size();
            conditions.add(filter.field() + " = :" + parameter);
            bindings.put(parameter, filter.valueType().cast(value));
        }
    }

    public String expression() {
        return conditions.isEmpty() ? "1 = 1" : String.join(" and ", conditions);
    }

    public Map<String, Object> bindings() {
        return Map.copyOf(bindings);
    }
}
```

```java
package example.shared.persistence;

import io.quarkus.panache.common.Sort;

public final class StableSort {
    private StableSort() {
    }

    public static Sort by(String field, Sort.Direction direction, String key, String... remainingKeyFields) {
        var sort = Sort.by(field, direction).and(key);
        for (String keyField : remainingKeyFields) {
            sort.and(keyField);
        }
        return sort;
    }
}
```

## DTOs and mapper

```java
package example.catalog.dto.request;

import example.catalog.model.TrackCategory;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

public record CreateTrackRequest(
        @NotBlank @Size(max = 120) String title,
        @NotNull TrackCategory category) {
}
```

```java
package example.catalog.dto.request;

public record TrackSearchRequest(String page, String size, String category, String status, String sort) {
}
```

```java
package example.catalog.dto.response;

import example.catalog.model.TrackCategory;
import example.catalog.model.TrackStatus;

import java.util.UUID;

public record TrackResponse(UUID id, String title, TrackCategory category, TrackStatus status) {
}
```

```java
package example.catalog.mapper;

import example.catalog.dto.request.TrackSearchRequest;
import example.catalog.dto.response.TrackResponse;
import example.catalog.entity.TrackEntity;
import example.catalog.model.TrackCategory;
import example.catalog.model.TrackFilter;
import example.catalog.model.TrackOrder;
import example.catalog.model.TrackStatus;
import example.shared.paging.PageRequest;
import example.shared.validation.QueryValues;
import jakarta.enterprise.context.ApplicationScoped;

@ApplicationScoped
public class TrackMapper {
    public TrackResponse toResponse(TrackEntity track) {
        return new TrackResponse(track.id(), track.title(), track.category(), track.status());
    }

    public TrackFilter toFilter(TrackSearchRequest input) {
        return new TrackFilter(
                QueryValues.optionalEnum(input.category(), TrackCategory.class, "category"),
                QueryValues.optionalEnum(input.status(), TrackStatus.class, "status"));
    }

    public PageRequest toPage(TrackSearchRequest input) {
        return new PageRequest(
                QueryValues.integer(input.page(), "page"),
                QueryValues.integer(input.size(), "size"));
    }

    public TrackOrder toOrder(TrackSearchRequest input) {
        return QueryValues.optionalEnum(input.sort(), TrackOrder.class, "sort");
    }
}
```

## Repository, service and resource

The repository inherits CRUD. Its custom query applies the same filter to rows and count through a single request-local Panache query. The example has no additional repository behavior that requires a base class.

```java
package example.catalog.repository;

import example.catalog.entity.TrackEntity;
import example.catalog.model.TrackCategory;
import example.catalog.model.TrackFilter;
import example.catalog.model.TrackOrder;
import example.catalog.model.TrackStatus;
import example.shared.paging.PageRequest;
import example.shared.paging.PageResult;
import example.shared.persistence.EqualityFilter;
import example.shared.persistence.PanachePages;
import example.shared.persistence.QueryPredicates;
import example.shared.persistence.StableSort;
import io.quarkus.hibernate.orm.panache.PanacheRepositoryBase;
import io.quarkus.panache.common.Sort;
import jakarta.enterprise.context.ApplicationScoped;

import java.util.UUID;

@ApplicationScoped
public class TrackRepository implements PanacheRepositoryBase<TrackEntity, UUID> {
    private static final EqualityFilter<TrackCategory> CATEGORY =
            new EqualityFilter<>("category", TrackCategory.class);
    private static final EqualityFilter<TrackStatus> STATUS =
            new EqualityFilter<>("status", TrackStatus.class);

    public PageResult<TrackEntity> findPage(TrackFilter filter, TrackOrder order, PageRequest page) {
        QueryPredicates predicates = new QueryPredicates();
        predicates.equalIfPresent(CATEGORY, filter.category());
        predicates.equalIfPresent(STATUS, filter.status());

        Sort.Direction direction = switch (order) {
            case TITLE_ASC -> Sort.Direction.Ascending;
            case TITLE_DESC -> Sort.Direction.Descending;
        };
        var sort = StableSort.by("title", direction, "id");
        var query = find(predicates.expression(), sort, predicates.bindings());
        return PanachePages.read(query, page);
    }
}
```

```java
package example.catalog.service;

import example.catalog.dto.request.CreateTrackRequest;
import example.catalog.dto.request.TrackSearchRequest;
import example.catalog.dto.response.TrackResponse;
import example.catalog.entity.TrackEntity;
import example.catalog.mapper.TrackMapper;
import example.catalog.model.TrackOrder;
import example.catalog.model.TrackStatus;
import example.catalog.repository.TrackRepository;
import example.shared.paging.PageResult;
import jakarta.annotation.security.RolesAllowed;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.inject.Inject;
import jakarta.transaction.Transactional;

import java.util.Objects;
import java.util.Optional;
import java.util.UUID;

@ApplicationScoped
@RolesAllowed("catalog-editor")
public class TrackService {
    private final TrackRepository tracks;
    private final TrackMapper mapper;

    @Inject
    public TrackService(TrackRepository tracks, TrackMapper mapper) {
        this.tracks = tracks;
        this.mapper = mapper;
    }

    @Transactional
    public TrackResponse createDraft(CreateTrackRequest request) {
        var track = new TrackEntity(request.title().strip(), request.category(), TrackStatus.DRAFT);
        tracks.persist(track);
        return mapper.toResponse(track);
    }

    public Optional<TrackResponse> get(UUID id) {
        return tracks.findByIdOptional(id).map(mapper::toResponse);
    }

    @Transactional
    public PageResult<TrackResponse> list(TrackSearchRequest request) {
        var page = mapper.toPage(request);
        var filter = mapper.toFilter(request);
        var order = Objects.requireNonNullElse(mapper.toOrder(request), TrackOrder.TITLE_ASC);
        return tracks.findPage(filter, order, page).map(mapper::toResponse);
    }
}
```

```java
package example.catalog.resource;

import example.catalog.dto.request.CreateTrackRequest;
import example.catalog.dto.request.TrackSearchRequest;
import example.catalog.dto.response.TrackResponse;
import example.catalog.service.TrackService;
import example.shared.error.InvalidQuery;
import example.shared.paging.PageResult;
import jakarta.annotation.security.RolesAllowed;
import jakarta.inject.Inject;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;
import jakarta.ws.rs.Consumes;
import jakarta.ws.rs.DefaultValue;
import jakarta.ws.rs.GET;
import jakarta.ws.rs.POST;
import jakarta.ws.rs.Path;
import jakarta.ws.rs.PathParam;
import jakarta.ws.rs.Produces;
import jakarta.ws.rs.QueryParam;
import jakarta.ws.rs.core.Context;
import jakarta.ws.rs.core.MediaType;
import jakarta.ws.rs.core.Response;
import jakarta.ws.rs.core.UriInfo;

import java.util.Set;
import java.util.UUID;

@Path("/tracks")
@Produces(MediaType.APPLICATION_JSON)
@RolesAllowed("catalog-editor")
public class TrackResource {
    private static final Set<String> QUERY_FIELDS = Set.of("page", "size", "category", "status", "sort");
    private final TrackService tracks;

    @Inject
    public TrackResource(TrackService tracks) {
        this.tracks = tracks;
    }

    @POST
    @Consumes(MediaType.APPLICATION_JSON)
    public Response create(@Valid @NotNull CreateTrackRequest request, @Context UriInfo uri) {
        TrackResponse track = tracks.createDraft(request);
        var location = uri.getAbsolutePathBuilder().path(track.id().toString()).build();
        return Response.created(location).entity(track).build();
    }

    @GET
    @Path("/{id}")
    public Response get(@PathParam("id") UUID id) {
        return tracks.get(id)
                .map(track -> Response.ok(track).build())
                .orElseGet(() -> Response.status(Response.Status.NOT_FOUND).build());
    }

    @GET
    public PageResult<TrackResponse> list(
            @QueryParam("page") @DefaultValue("1") String page,
            @QueryParam("size") @DefaultValue("20") String size,
            @QueryParam("category") String category,
            @QueryParam("status") String status,
            @QueryParam("sort") String sort,
            @Context UriInfo uri) {
        uri.getQueryParameters().forEach((name, values) -> {
            if (!QUERY_FIELDS.contains(name) || values.size() != 1) {
                throw new InvalidQuery("Unsupported or repeated query parameter");
            }
        });
        return tracks.list(new TrackSearchRequest(page, size, category, status, sort));
    }
}
```

## Verification cases

- An editor creates a draft with a generated UUID and resolves the `Location` URL. Verify the normalized title and status in the row and response. Invalid body fields fail validation. An unauthorized caller gains no access, including through direct CDI service invocations from other entry points.
- Seed tied titles across categories and statuses. Verify each filter alone and in combination, both sorts, an empty page, totals, a missing UUID, early rejection of invalid or repeated parameters, and pagination bounds. Validate behavior when title values are equal.
- Run against a disposable PostgreSQL instance on the project's BOM. Compare actual migration, SQL behavior and API contract to the baseline if adapting this slice to existing code. For import, locking or bulk write changes, apply the [additional acceptance checks](delivery-gates.md).
