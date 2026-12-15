# NuGet package release

Sources retrieved 2026-12-11: Microsoft Learn, *Deleting packages* on
nuget.org (https://learn.microsoft.com/nuget/nuget-org/policies/deleting-packages)
and *Deprecating packages*
(https://learn.microsoft.com/nuget/nuget-org/deprecate-packages). Recheck a
deciding fact against the source when it is older than the release.

## Find

- `<Version>` or `<VersionPrefix>`/`<VersionSuffix>` in the `.csproj` or
  `Directory.Build.props`, the `.nuspec` if any, and the CI pack and push job.
- The live versions on the feed, and whether the package is signed.
- Target frameworks added or dropped since the live version.

## Stages

- Publish a pre-release version (`2.3.0-preview.1`). NuGet does not offer it
  to users who have not opted into pre-releases, so it is the first stage.
- A private or staging feed for internal consumers before nuget.org.

## Way back

- nuget.org does not delete packages; it **unlists** them. An unlisted version
  disappears from search and the package manager UI, but a project that names
  the exact version still restores it, so builds that already use it keep
  working.
- Deprecate the bad version with a reason and a suggested alternative.
  Visual Studio shows the warning on its Installed tab, and the .NET CLI lists
  it with `dotnet list package --deprecated`; a custom message appears only on
  nuget.org, not in those tools (checked 2026-12-14).
- Publish a fixed higher version.
- Deletion by the NuGet team happens only in exceptional cases such as
  copyright infringement or harmful content.

## Traps

- Assuming unlisting removes the package: restores with the exact version and
  floating ranges such as `1.0.0-*` can still pick it.
- Treating a version number as reusable after unlisting; plan a new number.
- Dropping a target framework or changing a public API in a minor version.

## Watch

New issues, failing builds reported by consumers, and download counts by
version on the package page.
