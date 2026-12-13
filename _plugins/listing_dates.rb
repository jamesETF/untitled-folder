# frozen_string_literal: true

# Puppy listings carry no `date:`. Jekyll 3.9 then gives each one the build time, and
# jekyll-seo-tag printed that as datePublished / article:published_time, so every deploy
# said every listing was published that day (and before its own dateModified).
# A `date:` in the listing would fix that but would also re-order the puppy grid, because
# Jekyll sorts a collection by date and only then by filename (the 01-, 02- prefixes).
# So listings carry `listed: YYYY-MM-DD` (the day the pup first went on the site) and this
# copies it into `date` after the collection has been read and sorted: honest dates, same order.
Jekyll::Hooks.register :site, :post_read do |site|
  collection = site.collections["french-bulldog-puppies"]
  next unless collection

  collection.docs.each do |doc|
    listed = doc.data["listed"]
    next unless listed

    doc.data["date"] = Jekyll::Utils.parse_date(
      listed.to_s, "Listing '#{doc.relative_path}' has an invalid `listed` date"
    )
  end
end
